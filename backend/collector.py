# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Coordinate lightweight one-second samples and on-demand detail requests."""
from collections import deque
import time

from .gpu_backends import GPUDevices
from .network import Network
from .system import System, process_name


class Collector:
    def __init__(self, gpu=None):
        self.system = System()
        self.network = Network()
        self.gpu = GPUDevices({"test": gpu}) if gpu is not None else GPUDevices.system()
        self.history = deque(maxlen=60)
        self.last = time.monotonic() - 1

    def subtick(self):
        self.tick(intermediate=True)

    def tick(self, intermediate=False):
        now = time.monotonic()
        elapsed = max(.1, now - self.last)
        self.last = now
        if elapsed > 3:
            self.history.clear()
        intermediate = intermediate and bool(self.history)
        self.system.tick(intermediate)
        self.network.tick(now, elapsed, intermediate)
        self.gpu.tick(reset=elapsed > 3, intermediate=intermediate)
        self.current = [self.system.cpu, self.system.memory["percent"], *self.network.rates]
        if not intermediate:
            self.history.append([self.system.history_cpu, self.current[1], *self.network.history_rates])

    def snapshot(self, mode):
        if mode.startswith("gpu"):
            return self.gpu.snapshot(mode, process_name)
        if mode == "compact":
            return dict(zip(("cpu", "ram", "down", "up"), self.current))
        if mode in ("cpuSummary", "cpuSummary:frequency"):
            return dict(cpu=self.current[0], temp=self.system.temperature(),
                        ghz=self.system.frequency() if mode.endswith(":frequency") else None,
                        history=[[r[0]] for r in list(self.history)[-25:]])
        if mode == "ramSummary":
            return dict(ram=self.current[1], used=self.system.memory["used"],
                        available=self.system.memory["available"],
                        history=[[r[1]] for r in list(self.history)[-25:]])
        if mode == "netDevices":
            return self.network.catalog()
        if mode.startswith(("net:", "netSummary:")):
            kind, scope = mode.split(":", 1)
            return self.network.snapshot(scope, summary=kind == "netSummary")
        if mode not in ("cpu", "ram", "net"):
            return {}
        if mode == "net":
            data = self.network.snapshot()
            data["history"] = [row[2:] for row in self.history]
        else:
            data = self.system.snapshot(mode)
            index = 0 if mode == "cpu" else 1
            data["history"] = [[row[index]] for row in self.history]
        return data

    def close(self):
        self.gpu.close()
        self.network.close()
