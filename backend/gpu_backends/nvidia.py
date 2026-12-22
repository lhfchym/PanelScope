# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Experimental NVML backend. Only import the optional binding on NVIDIA hosts."""
from pathlib import Path
import re
import time

from .api import Details, Discovery, PanelSensors, Sample


def present():
    if Path("/dev/nvidiactl").exists() or Path("/proc/driver/nvidia/gpus").exists():
        return True
    return any((d/"driver").resolve().name == "nvidia" for d in Path("/sys/bus/pci/devices").glob("*"))


def text(raw):
    return raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw)


def pci_key(bus_id):
    match = re.fullmatch(r"(?:0000)?([a-f0-9]{4}:[a-f0-9]{2}:[a-f0-9]{2}\.[0-7])", text(bus_id).lower())
    return match[1] if match else None


def number(value, maximum=2**63-1):
    return value if type(value) is int and 0 <= value <= maximum else None


def watts(value):
    value = number(value, 2**31-1)
    return round(value/1000, 1) if value is not None else None


def detect(nv=None):
    if nv is None:
        if not present():
            return Discovery(issue="gpu-absent")
        try:
            import pynvml as nv
        except (ImportError, OSError):
            return Discovery(issue="nvml-binding")
    if not all(hasattr(nv, k) for k in ("nvmlInit", "nvmlShutdown", "NVMLError")):
        return Discovery(issue="nvml-binding")

    def release():
        try:
            nv.nvmlShutdown()
        except (nv.NVMLError, OSError):
            pass

    started = False
    cards = []
    issue = "nvml-driver"
    try:
        nv.nvmlInit()
        started = True
        for index in range(nv.nvmlDeviceGetCount()):
            try:
                handle = nv.nvmlDeviceGetHandleByIndex(index)
                key = pci_key(nv.nvmlDeviceGetPciInfo(handle).busId)
                if key:
                    cards.append(Nvidia(nv, handle, key))
            except OSError:
                continue
            except nv.NVMLError as exc:
                if exc.value == nv.NVML_ERROR_NO_PERMISSION:
                    issue = "gpu-permission"
    except nv.NVMLError as exc:
        if exc.value == nv.NVML_ERROR_NO_PERMISSION:
            issue = "gpu-permission"
    except (OSError, AttributeError, TypeError):
        issue = "nvml-binding"
    if not cards:
        if started:
            release()
        return Discovery(issue=issue)
    return Discovery(cards=cards, release=release)


class Nvidia:
    driver = "nvidia"
    experimental = True

    def __init__(self, nv, handle, key):
        self.nv = nv
        self.mismatch = getattr(nv, "NVMLLibraryMismatchError", ())
        self.handle = handle
        self.pci = key
        self.name = text(self.query("Name") or "NVIDIA")
        self.reset()

    def query(self, field, *args):
        fn = getattr(self.nv, "nvmlDeviceGet"+field, None)
        if fn is None:
            return None
        try:
            return fn(self.handle, *args)
        except self.mismatch:
            if field.endswith("RunningProcesses"):
                return self.query(field+"_v2", *args)
        except self.nv.NVMLError as exc:
            if field.startswith(("GraphicsRunningProcesses", "ComputeRunningProcesses", "ProcessUtilization")):
                if exc.value == self.nv.NVML_ERROR_NO_PERMISSION:
                    raise PermissionError("NVML process counters denied") from exc
                if field == "ProcessUtilization" and exc.value == self.nv.NVML_ERROR_NOT_FOUND:
                    return ()  # No samples newer than the requested timestamp.
            if exc.value == self.nv.NVML_ERROR_FUNCTION_NOT_FOUND and field.endswith("RunningProcesses"):
                return self.query(field+"_v2", *args)
            if exc.value == self.nv.NVML_ERROR_GPU_IS_LOST:
                raise OSError("NVML lost the GPU") from exc
        except (OSError, AttributeError, TypeError, ValueError):
            # Older bindings and drivers may expose different optional APIs.
            pass
        return None

    def reset(self):
        self.sensors = None
        self.last_seen = 0
        self.recent = {}

    def sample(self):
        self.sensors = None
        rates = self.query("UtilizationRates")
        memory = self.query("MemoryInfo")
        usage = number(getattr(rates, "gpu", None), 100)
        used = number(getattr(memory, "used", None))
        total = number(getattr(memory, "total", None)) or None
        temp = number(self.query("Temperature", self.nv.NVML_TEMPERATURE_GPU), 200)
        power = watts(self.query("PowerUsage"))
        if usage is None and used is None and temp is None and power is None:
            return None
        return Sample(self.name, usage, used, total, temp=temp, watts=power)

    def panel_sensors(self):
        if self.sensors is None:
            self.sensors = PanelSensors(
                # GetFanSpeed is a percentage, never present it as RPM.
                fan=number(self.query("FanSpeedRPM"), 100000),
                core_mhz=number(self.query("ClockInfo", self.nv.NVML_CLOCK_GRAPHICS), 100000))
        return self.sensors

    def processes(self, process_name):
        denied = False
        available = False

        def query(field, *args):
            nonlocal denied, available
            try:
                result = self.query(field, *args)
            except PermissionError:
                denied = True
                if field == "ProcessUtilization":
                    self.recent.clear()
                    self.last_seen = 0
                return ()
            if result is not None:
                available = True
            return result or ()

        # A CUDA application may also own a graphics context.
        resident = {}
        for field in ("GraphicsRunningProcesses", "ComputeRunningProcesses"):
            for proc in query(field):
                size = number(proc.usedGpuMemory)
                if proc.pid not in resident or (size is not None and size > (resident[proc.pid] or 0)):
                    resident[proc.pid] = size

        now = time.time_ns() // 1000
        cutoff = now - 2_000_000
        since = max(self.last_seen, cutoff) if self.last_seen <= now else cutoff
        self.recent = {pid: pair for pid, pair in self.recent.items() if cutoff <= pair[0] <= now}
        self.last_seen = since
        for row in query("ProcessUtilization", since):
            if row.timeStamp <= max(since, self.recent.get(row.pid, (0,))[0]):
                continue
            # memUtil is bandwidth utilization, not allocated VRAM.
            rates = [number(v, 100) for v in (row.smUtil, row.encUtil, row.decUtil)]
            busy = max((v for v in rates if v is not None), default=None)
            self.recent[row.pid] = (row.timeStamp, busy)
            self.last_seen = max(self.last_seen, row.timeStamp)

        if denied and not available:
            self.recent.clear()
            self.last_seen = 0
            raise PermissionError("No accessible NVML process counters")
        rows = []
        for pid in sorted(resident.keys() | self.recent.keys()):
            busy = self.recent.get(pid, (None, None))[1]
            if pid > 0 and (busy or resident.get(pid)):
                name = process_name(pid)
                if name:
                    rows.append((name, pid, busy, resident.get(pid)))
        return rows

    def details(self, process_name):
        engines = []
        for key, field in (("enc", "EncoderUtilization"), ("dec", "DecoderUtilization")):
            result = self.query(field)
            if result and number(result[0], 100) is not None:
                engines.append((key, result[0]))
        sensors = self.panel_sensors()
        try:
            rows, issue = self.processes(process_name), ""
        except PermissionError:
            rows, issue = [], "gpu-permission"
        return Details(rows=rows, ready=not issue, issue=issue, engines=engines,
                       cap=watts(self.query("PowerManagementLimit")), fan=sensors.fan,
                       core_mhz=sensors.core_mhz,
                       mem_mhz=number(self.query("ClockInfo", self.nv.NVML_CLOCK_MEM), 100000))
