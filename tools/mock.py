# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Synthetic fixtures for previewing widgets, without querying the host."""
from collections import deque
from math import sin

from backend.gpu_backends import GPUDevices, GPUManager
from backend.gpu_backends.api import Details, PanelSensors, Sample

GIB = 1024**3
PROFILES = ("amd", "nvidia", "intel")
SCENARIOS = ("normal", "full", "memory-full", "missing-sensors", "unavailable", "dual")
APPS = ("Blender", "Firefox", "Firefox", "Kdenlive", "Plasma", "OBS Studio")
WEIGHTS = (.41, .16, .08, .19, .04, .12)


def processes(usage, memory):
    return [(name, 1200+i, round(usage*weight, 2), int(memory*WEIGHTS[-1-i]))
            for i, (name, weight) in enumerate(zip(APPS, WEIGHTS))]


class MockGPU:
    """Illustrative numbers only. These profiles do not emulate driver APIs."""

    def __init__(self, profile, scenario="normal"):
        self.profile = profile
        self.scenario = scenario
        self.frame = 0
        self.reset()

    def reset(self):
        self.current = None

    def sample(self):
        if self.scenario == "unavailable":
            return None
        self.frame += 1
        t = self.frame
        usage = round(51 + 22*sin(t*.39) + 15*sin(t*.85) + 9*sin(t*1.7))
        ratio = .46 + .12*sin(t*.16) + .06*sin(t*.36)
        if self.scenario == "full":
            usage = 100
        if self.scenario == "memory-full":
            ratio = 1
        total = {"amd": 16, "nvidia": 12, "intel": 8}[self.profile] * GIB
        name = {"amd": "AMD Radeon", "nvidia": "NVIDIA", "intel": "Intel"}[self.profile]
        sensors = self.scenario != "missing-sensors"
        self.current = Sample(
            name=name+" · Mock", usage=usage, used=int(total*ratio), total=total,
            temp=round(36+usage*.42) if sensors else None,
            watts=round(9+usage*(.35 if self.profile == "intel" else 2)) if sensors else None,
            shared=self.profile == "intel")
        return self.current

    def panel_sensors(self):
        s = self.current
        if s.temp is None:
            return PanelSensors()
        return PanelSensors(hot=None if s.shared else s.temp+11,
                            fan=None if s.shared else 780+s.usage*8,
                            core_mhz=600+14*s.usage)

    def details(self, process_name):
        s = self.current
        engines = [("gfx", s.usage), ("compute", round(s.usage*.38, 1))]
        if self.profile == "amd":
            engines.append(("video", 18))
        else:
            engines.extend([("dec", 12), ("enc", 6)])
        engines.append(("dma", 9))
        sensors = self.panel_sensors()
        metrics = dict(hot=sensors.hot, fan=sensors.fan, core_mhz=sensors.core_mhz)
        if s.temp is not None:
            metrics.update(cap=50 if s.shared else 250)
            if not s.shared:
                metrics.update(mem_temp=s.temp+4, mem_mhz=2200)
        return Details(rows=processes(s.usage, s.used), engines=engines, ready=True, **metrics)


class MockCollector:
    """A full minute of consistent synthetic data from the first frame."""

    def __init__(self, profile="amd", scenario="normal", device=0):
        if profile not in PROFILES or scenario not in SCENARIOS:
            raise ValueError("Unknown mock profile or scenario")
        cards = {"mock0": GPUManager(MockGPU(profile, scenario))}
        if scenario == "dual":
            other = "intel" if profile != "intel" else "amd"
            cards["mock1"] = GPUManager(MockGPU(other, scenario))
        self.gpu = GPUDevices(cards, "mock1" if scenario == "dual" and device else "mock0")
        self.frame = 0
        self.history = deque(maxlen=60)
        self.totals = [128*GIB, 36*GIB]
        for _ in range(60):
            self.tick()

    def tick(self):
        self.frame += 1
        t = self.frame
        self.gpu.tick()
        self.cores = [round(35 + 19*sin(i+t*.3) + 13*sin(i*.18+t*.82)) for i in range(12)]
        cpu = round(sum(self.cores)/len(self.cores), 1)
        ram = round(43 + 8*sin(t*.13) + 2*sin(t*.4), 1)
        down = round((7 + 3*sin(t*.37) + 2*sin(t*1.8))*1024**2)
        up = round((412 + 205*sin(t*.85))*1024)
        self.totals = [self.totals[0]+down, self.totals[1]+up]
        self.history.append([cpu, ram, down, up])

    def snapshot(self, mode):
        cpu, ram, down, up = self.history[-1]
        if mode.startswith("gpu"):
            return self.gpu.snapshot(mode, str)
        if mode == "compact":
            return dict(cpu=cpu, ram=ram, down=down, up=up)
        if mode in ("cpuSummary", "cpuSummary:frequency"):
            return dict(cpu=cpu, temp=54, ghz=3.74 if mode.endswith(":frequency") else None,
                        history=[[r[0]] for r in list(self.history)[-25:]])
        if mode == "ramSummary":
            used = round(32*GIB*ram/100)
            return dict(ram=ram, used=used, available=32*GIB-used,
                        history=[[r[1]] for r in list(self.history)[-25:]])
        if mode == "cpu":
            return dict(usage=cpu, cores=self.cores, ghz=3.74, temp=54, load=[2.3, 1.8, 2.5],
                        history=[[r[0]] for r in self.history], rows=processes(cpu, 0))
        if mode == "ram":
            total = 32*GIB
            used = round(total*ram/100)
            return dict(percent=ram, used=used, total=total, available=total-used, cache=5*GIB,
                        free=total-used-5*GIB, shared=GIB//4, swap=8*GIB, swapped=GIB//2,
                        history=[[r[1]] for r in self.history],
                        rows=[(n, pid, mem, 0) for n, pid, _, mem in processes(0, used)])
        if mode == "netDevices":
            return dict(devices=[dict(key="eth0", label="eth0"), dict(key="br0", label="br0", virtual=True)])
        if mode == "net" or mode.startswith(("net:", "netSummary:")):
            kind, _, scope = mode.partition(":")
            if scope not in ("", "all", "if:eth0", "if:br0"):
                return dict(unavailable=True, nic=scope.removeprefix("if:"), history=[])
            bridge = scope == "if:br0"
            factor = 1 if bridge else 9 if scope == "all" else 8
            rates = [n*factor//8 for n in (down, up)]
            if kind == "netSummary":
                return dict(down=rates[0], up=rates[1])
            totals = [n*factor//8 for n in self.totals]
            unattributed = [down//16, up//8]
            return dict(nic="br0" if bridge else "eth0", count=2 if scope == "all" else 1,
                        speed=0 if bridge else 2500, duplex="full", connected=True,
                        virtual={"br0": [n//8 for n in self.totals]}, rates=rates, totals=totals,
                        today=[n//4 for n in totals], month=[n*3 for n in totals],
                        history=[[n*factor//8 for n in r[2:]] for r in self.history],
                        unattributed=unattributed, rows=processes(down-unattributed[0], up-unattributed[1]))
        return {}

    def close(self):
        pass
