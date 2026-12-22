# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Common GPU sampling, history and PanelScope wire format."""
from collections import deque
from math import isfinite
from typing import Iterable, Optional

from .api import Backend, Details, Discovery, PanelSensors, Probe, Sample


class GPUManager:
    def __init__(self, backend: Optional[Backend]):
        self.backend = backend
        self.current: Optional[Sample] = None
        self.history = deque(maxlen=60)
        self._sensors = None

    @classmethod
    def detect(cls, probes: Iterable[Probe]):
        """Choose the first available device in probe order."""
        for probe in probes:
            try:
                backend = probe()
            except OSError:
                continue
            if backend is not None:
                return cls(backend)
        return cls(None)

    @classmethod
    def system(cls):
        from . import amdgpu
        return cls.detect([amdgpu.probe])

    def reset(self):
        self.current = None
        self.history.clear()
        self._sensors = None
        if self.backend is not None:
            self.backend.reset()

    def tick(self, reset=False, intermediate=False):
        if self.backend is None:
            return
        if reset:
            self.reset()
        interval_sample = getattr(self.backend, "sample_interval", None)
        try:
            if interval_sample:
                reading, history_usage = interval_sample(intermediate)
            else:
                reading = self.backend.sample()
        except OSError:
            reading = None
        if reading is None or (reading.usage is not None and
                               (not isfinite(reading.usage) or not 0 <= reading.usage <= 100)):
            if self.current is not None:
                self.reset()
            return
        self._sensors = None
        self.current = reading
        if reading.usage is None:
            self.history.clear()
            return
        if interval_sample:
            # Asynchronous counters may finish a whole interval on a subtick.
            if history_usage is None:
                return
        else:
            if intermediate and self.history:
                return
            history_usage = reading.usage
        point = [history_usage]
        if reading.total and reading.total > 0 and reading.used is not None:
            point.append(round(min(100, max(0, reading.used * 100 / reading.total)), 2))
        if self.history and len(point) != len(self.history[-1]):
            self.history.clear()
        self.history.append(point)

    def _data(self, length):
        sample = self.current
        return dict(driver=getattr(self.backend, "driver", ""), estimated=sample.estimated,
                    name=sample.name, usage=sample.usage, used=sample.used, total=sample.total,
                    temp=sample.temp, watts=sample.watts, shared=sample.shared,
                    history=list(self.history)[-length:])

    def summary(self, sensors=False):
        if self.current is None:
            return {}
        data = self._data(25)
        if sensors:
            if self._sensors is None:
                try:
                    self._sensors = self.backend.panel_sensors()
                except OSError:
                    self._sensors = PanelSensors()
            data.update(hot=self._sensors.hot, fan=self._sensors.fan, coreMHz=self._sensors.core_mhz)
        return data

    def snapshot(self, process_name):
        if self.current is None:
            return {"unavailable": True, "rows": [], "history": []}
        try:
            extra = self.backend.details(process_name)
        except OSError as exc:
            extra = Details(issue="gpu-permission" if isinstance(exc, PermissionError) else "gpu-details")
        return dict(self._data(60), rows=extra.rows, engines=extra.engines, ready=extra.ready,
                    issue=extra.issue,
                    hot=extra.hot, memTemp=extra.mem_temp, cap=extra.cap, fan=extra.fan,
                    coreMHz=extra.core_mhz, memMHz=extra.mem_mhz)


class GPUDevices:
    """Independent histories per device. Never substitute another card for a saved ID."""

    def __init__(self, cards, default=None, reason="gpu-absent"):
        self.releases = []
        self.status = {}
        self.reason = reason
        self.cards = cards
        self.default = default or next(iter(cards), "")
        self.missing = GPUManager(None)

    @classmethod
    def system(cls):
        from . import amdgpu, intel, nvidia
        return cls.discover([("amdgpu", amdgpu.detect), ("nvidia", nvidia.detect),
                             ("intel", intel.detect)])

    @classmethod
    def discover(cls, drivers):
        result = cls({})
        for driver, probe in drivers:
            try:
                found = probe()
            except (ImportError, OSError):
                found = Discovery(issue="gpu-counters")
            if found.release:
                result.releases.append(found.release)
            result.status[driver] = found.issue or "ok"
            if found.issue and found.issue != "gpu-absent":
                result.reason = found.issue
            for card in found.cards:
                if card.pci not in result.cards:
                    result.cards[card.pci] = GPUManager(card)
        result.default = next(iter(result.cards), "")
        return result

    def close(self):
        while self.releases:
            self.releases.pop()()

    def tick(self, **kwargs):
        for card in self.cards.values():
            card.tick(**kwargs)

    def snapshot(self, mode, process_name):
        if mode == "gpuDevices":
            return {"devices": [
                {"key": key, "driver": getattr(card.backend, "driver", ""),
                 "experimental": getattr(card.backend, "experimental", False),
                 "label": (card.current.name if card.current else getattr(card.backend, "name", "GPU"))+" · "+key}
                for key, card in self.cards.items() if card.backend is not None
            ]}
        command, _, key = mode.partition(":")
        card = self.cards.get(key or self.default, self.missing)
        if command not in ("gpu", "gpuSummary", "gpuSummarySensors"):
            return {}
        if card.current is None:
            issue = ("gpu-selected" if key and key not in self.cards else
                     self.reason if not self.cards else "gpu-offline")
            return dict(unavailable=True, issue=issue, history=[], rows=[])
        activate = getattr(card.backend, "activate", None)
        if activate:
            activate()
        if command in ("gpuSummary", "gpuSummarySensors"):
            return card.summary(sensors=command == "gpuSummarySensors")
        return card.snapshot(process_name)
