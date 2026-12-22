# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""AMDGPU device discovery, sysfs telemetry and optional process details."""
from pathlib import Path
import time

from ..system import read
from .api import Details, Discovery, PanelSensors, Sample
from .amd_clients import calculate, collect_clients
from .drm import find_handles, number

DRM = Path("/sys/class/drm")
IDS = Path("/usr/share/libdrm/amdgpu.ids")
SCAN_NS = 3_500_000_000
CACHE_NS = 500_000_000


def model_name(device, ids):
    did = read(device / "device").removeprefix("0x").upper()
    rev = read(device / "revision").removeprefix("0x").upper()
    for line in read(ids).splitlines():
        parts = [s.strip() for s in line.split(",", 2)]
        if len(parts) == 3 and parts[:2] == [did, rev]:
            return parts[2].removeprefix("AMD ")
    return "AMD Radeon"


def unavailable_reason(root=DRM):
    cards = list(root.glob("card[0-9]*"))
    for card in cards:
        device = card/"device"
        if (device/"driver").resolve().name == "amdgpu":
            try:
                (device/"gpu_busy_percent").read_text()
            except PermissionError:
                return "gpu-permission"
            except OSError:
                pass
            return "gpu-counters"
    return "gpu-unsupported" if cards else "gpu-absent"


def probe(root=DRM, ids=IDS):
    return next(discover(root, ids), None)


def discover(root=DRM, ids=IDS):
    cards = [card for card in root.glob("card[0-9]*") if card.name[4:].isdigit()]
    for card in sorted(cards, key=lambda path: int(path.name[4:])):
        device = card / "device"
        if (device / "driver").resolve().name != "amdgpu":
            continue
        if number(device / "gpu_busy_percent") is not None:
            try:
                yield AMDGPU(device, ids)
            except OSError:
                continue


def detect(root=DRM, ids=IDS):
    cards = list(discover(root, ids))
    return Discovery(cards, "" if cards else unavailable_reason(root))


class AMDGPU:
    driver = "amdgpu"

    def __init__(self, device, ids=IDS):
        # DRM card numbers can be reused. Pin every sensor path to the
        # discovered device, and verify that the DRM link still refers to it.
        self.link = device
        device = self.device = device.resolve(strict=True)
        self.name = model_name(device, ids)
        # On devices without a local heap only report GTT allocation, never
        # equate the system RAM size with a dedicated VRAM budget.
        self.shared = (number(device/"mem_info_vram_total") == 0 and
                       (device/"mem_info_gtt_used").is_file())
        self.pci = device.name
        self.devices = {"/dev/dri/" + p.name for p in (device / "drm").glob("*")}
        self.hw = next((device / "hwmon").glob("hwmon*"), device)
        major = number(device / "ip_discovery/die/0/UVD/0/major")
        self.unified = (major or 0) >= 4
        self.temps = {read(p): p.with_name(p.name.replace("label", "input"))
                      for p in self.hw.glob("temp*_label")}
        self.reset()

    def reset(self):
        self.sensors = None
        self.past = {}
        self.last = None
        self.scan_time = None
        self.handles = []
        self.result = Details()

    def temperature(self, key):
        return number(self.temps[key], 1000) if key in self.temps else None

    def sample(self):
        if self.link.resolve() != self.device or (self.device/"driver").resolve().name != self.driver:
            return None
        if self.last is not None and time.monotonic_ns() - self.last > SCAN_NS:
            self.reset()
        self.sensors = None
        busy = number(self.device / "gpu_busy_percent")
        if busy is None:
            return None
        return Sample(name=self.name, usage=busy,
                      used=number(self.device / ("mem_info_gtt_used" if self.shared else "mem_info_vram_used")),
                      total=None if self.shared else number(self.device / "mem_info_vram_total") or None,
                      shared=self.shared,
                      temp=self.temperature("edge"),
                      watts=number(self.hw / "power1_average", 1_000_000))

    def panel_sensors(self):
        if self.sensors is None:
            self.sensors = PanelSensors(hot=self.temperature("junction"),
                                        fan=number(self.hw / "fan1_input"),
                                        core_mhz=number(self.hw / "freq1_input", 1_000_000))
        return self.sensors

    def engines(self, totals, ready):
        def usage(key):
            return totals.get(key) if ready else None

        engines = [("gfx", usage("gfx")), ("compute", usage("compute"))]
        if self.unified:
            video = number(self.device / "vcn_busy_percent")
            engines.append(("video", video if video is not None else usage("video")))
        else:
            engines.extend([("dec", usage("dec")), ("enc", usage("enc"))])
        engines.append(("dma", usage("dma")))
        if "jpeg" in totals:
            engines.append(("jpeg", usage("jpeg")))
        return engines

    def details(self, process_name):
        now = time.monotonic_ns()
        if self.last is not None and now - self.last < CACHE_NS:
            return self.result
        if self.scan_time is None or now - self.scan_time >= SCAN_NS:
            self.handles = find_handles(self.devices)
            self.scan_time = now
        current = collect_clients(self.pci, self.handles, "gtt" if self.shared else "vram")
        now = time.monotonic_ns()
        elapsed = now - self.last if self.last is not None else 0
        previous = self.past if 0 < elapsed < SCAN_NS else {}
        data, totals = calculate(current, previous, elapsed, self.unified)
        # A missing client counter makes the PID total unknown, but a
        # positive allocation on any other client still makes it visible.
        resident = {pid for pid, size, _ in current.values() if size}
        self.last, self.past = now, current
        rows = []
        for pid, busy, mem in data:
            name = process_name(pid)
            if name and (busy or pid in resident):
                rows.append((name, pid, busy, mem))
        # A completed empty scan needs no per-client delta to be meaningful.
        has_delta = bool(previous.keys() & current.keys())
        sensors = self.panel_sensors()
        self.result = Details(
            rows=rows, engines=self.engines(totals, has_delta), ready=not current or has_delta,
            hot=sensors.hot, mem_temp=self.temperature("mem"),
            cap=number(self.hw / "power1_cap", 1_000_000),
            fan=sensors.fan, core_mhz=sensors.core_mhz,
            mem_mhz=number(self.hw / "freq2_input", 1_000_000))
        return self.result
