# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Experimental Intel i915 and Xe estimates from visible DRM clients."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import re
import time
from typing import Optional

from ..system import read
from .api import Details, Discovery, PanelSensors, Sample
from .drm import fields, find_handles, number

ENGINES = {
    "i915": {"render": "gfx", "compute": "compute", "video": "video",
             "video-enhance": "enhance", "copy": "dma"},
    "xe": {"rcs": "gfx", "ccs": "compute", "vcs": "video", "vecs": "enhance", "bcs": "dma"},
}
SCAN_NS = 3_500_000_000
ACTIVE_NS = 6_000_000_000  # Keep sampling across the five-second panel interval.


@dataclass
class Client:
    pid: int
    local: Optional[int]
    shared: Optional[int]
    counters: dict


def resident(values, regions):
    sizes = []
    for key, value in values.items():
        if re.fullmatch(r"resident-(?:" + regions + r")\d*", key):
            match = re.fullmatch(r"(\d+)(?:\s+(B|KiB|MiB|GiB))?", value)
            if match:
                unit = match[2] or "B"
                sizes.append(int(match[1]) * 1024**("B", "KiB", "MiB", "GiB").index(unit))
    return sum(sizes) if sizes else None


def parse_client(raw, pci, driver, pid):
    values = fields(raw)
    cid = values.get("client-id", "")
    if values.get("driver") != driver or values.get("pdev") != pci or not cid.isdecimal():
        return None
    counters = {}
    for key, engine in ENGINES[driver].items():
        capacity = values.get("engine-capacity-"+key, "1")
        if not capacity.isdecimal() or int(capacity) == 0:
            continue
        if driver == "i915":
            busy = values.get("engine-"+key, "")
            if busy.endswith(" ns") and busy[:-3].isdecimal():
                counters[engine] = (int(busy[:-3]), None, int(capacity))
        else:
            busy, total = values.get("cycles-"+key, ""), values.get("total-cycles-"+key, "")
            if busy.isdecimal() and total.isdecimal():
                counters[engine] = (int(busy), int(total), int(capacity))
    return cid, Client(pid, resident(values, "local|vram"), resident(values, "system|gtt"), counters)


def collect(devices, pci, driver, handles):
    if handles is None:
        handles = find_handles(devices)
    clients = {}
    for pid, fd in handles:
        item = parse_client(read(f"/proc/{pid}/fdinfo/{fd}"), pci, driver, pid)
        if item:
            # Inherited descriptors may reference the same DRM client.
            clients.setdefault(*item)
    return time.monotonic_ns(), handles, clients


def estimate(current, previous, elapsed):
    shared = not any(c.local is not None for c in current.values())
    memory = defaultdict(int)
    loads = defaultdict(lambda: defaultdict(float))
    totals = defaultdict(float)
    engines = {}
    for cid, client in current.items():
        pid = client.pid
        size = client.shared if shared else client.local
        if size is not None:
            memory[pid] += size
        old = previous.get(cid)
        for engine, (busy, total, capacity) in client.counters.items():
            engines[engine] = None
            if not (0 < elapsed < SCAN_NS and old and old.pid == pid and engine in old.counters):
                continue
            last, base, count = old.counters[engine]
            interval = elapsed if total is None else total - base
            if interval == 0 and count == capacity:
                client.counters[engine] = old.counters[engine]
                continue
            if interval <= 0 or count != capacity:
                continue
            if busy < last:
                # Keep the previous busy count in the next baseline while
                # advancing the Xe clock. A clock reset starts a new epoch.
                client.counters[engine] = (last, total, capacity)
                continue
            value = 100 * (busy - last) / (interval * capacity)
            loads[pid][engine] += value
            totals[engine] += value

    def percent(value):
        return round(min(value, 100), 2) if value is not None else None

    engines.update({key: percent(value) for key, value in totals.items()})
    rows = [(pid, percent(max(loads[pid].values(), default=None)), memory.get(pid))
            for pid in sorted(memory.keys() | loads.keys())]
    return (percent(max(totals.values(), default=None)), sum(memory.values()) if memory else None,
            shared, rows, list(engines.items()))


def detect(root=Path("/sys/class/drm")):
    cards = []
    paths = [p for p in root.glob("card[0-9]*") if p.name[4:].isdecimal()]
    for path in sorted(paths, key=lambda p: int(p.name[4:])):
        driver = (path/"device/driver").resolve().name
        if driver in ENGINES:
            cards.append(Intel(path, driver))

    def release():
        for card in cards:
            card.close()

    return Discovery(cards, "" if cards else "gpu-absent", release)


class Intel:
    experimental = True

    def __init__(self, path, driver):
        self.driver = driver
        self.name = f"Intel GPU ({driver})"
        self.device = path/"device"
        self.pci = self.device.resolve().name
        self.devices = {"/dev/dri/"+p.name for p in (self.device/"drm").glob("*")}
        self.hw = next((self.device/"hwmon").glob("hwmon*"), self.device)
        self.freq = self.device/"tile0/gt0/freq0/act_freq" if driver == "xe" else path/"gt/gt0/rps_act_freq_mhz"
        if driver == "i915" and not self.freq.exists():
            self.freq = path/"gt_act_freq_mhz"
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="intel-drm")
        self.pending = None
        self.reset()

    def close(self):
        self.worker.shutdown(wait=True, cancel_futures=True)

    def reset(self):
        if self.pending:
            self.pending.cancel()
            self.pending = None
        self.active_until = self.scanned = self.last = 0
        self.handles = None
        self.previous = {}
        self.history_clients = {}
        self.history_stamp = 0
        self.history_start = 0
        self.readings = estimate({}, {}, 0)

    def activate(self):
        now = time.monotonic_ns()
        if self.active_until and now > self.active_until:
            self.reset()
        self.active_until = now + ACTIVE_NS
        # Requests may arrive midway between ticks. Only bootstrap here;
        # subsequent jobs are started by the collector, never the pollers.
        if not self.last:
            self.schedule(now)

    def schedule(self, now, intermediate=False):
        if self.pending is None:
            if self.handles is None or now - self.scanned >= SCAN_NS:
                self.handles, self.scanned = None, now
            self.pending_start = now
            self.pending_full = not intermediate or now - self.history_start >= 1_000_000_000
            self.pending = self.worker.submit(collect, self.devices, self.pci, self.driver, self.handles)

    def sample(self):
        return self.sample_interval(False)[0]

    def sample_interval(self, intermediate):
        """Keep a full-tick baseline independent of the last live reading."""
        if self.device.resolve().name != self.pci or not (self.device/"driver").exists():
            return None, None
        now = time.monotonic_ns()
        history_usage = None
        if self.active_until and now > self.active_until:
            self.reset()
        if self.pending and self.pending.done():
            job, self.pending = self.pending, None
            stamp, self.handles, current = job.result()
            self.readings = estimate(current, self.previous, stamp - self.last)
            if self.pending_full:
                # Drop a short bootstrap interval, but use actual completion
                # timestamps for rates, including the Xe device clock.
                if self.pending_start - self.history_start >= 900_000_000:
                    if self.history_stamp == self.last:
                        history_usage = self.readings[0]
                    else:
                        history_usage = estimate(current, self.history_clients, stamp - self.history_stamp)[0]
                self.history_start = self.pending_start
                self.history_clients, self.history_stamp = current, stamp
            self.previous, self.last = current, stamp
        if self.active_until:
            self.schedule(now, intermediate)
        if self.last and now - self.last >= SCAN_NS:
            self.readings = estimate({}, {}, 0)
        usage, used, shared, _, _ = self.readings
        sample = Sample(self.name, usage, used=used, shared=shared, estimated=True,
                        temp=number(self.hw/"temp1_input", 1000),
                        watts=number(self.hw/"power1_average", 1_000_000))
        return sample, history_usage

    def panel_sensors(self):
        return PanelSensors(fan=number(self.hw/"fan1_input"), core_mhz=number(self.freq))

    def details(self, process_name):
        _, _, _, data, engines = self.readings
        rows = [(name, pid, busy, size) for pid, busy, size in data
                if (busy or size) and (name := process_name(pid))]
        sensors = self.panel_sensors()
        return Details(rows=rows, engines=engines, ready=bool(self.last),
                       fan=sensors.fan, core_mhz=sensors.core_mhz)
