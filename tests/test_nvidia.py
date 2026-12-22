# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest
from types import SimpleNamespace as Record
from unittest.mock import patch

from backend.gpu_backends import GPUDevices, nvidia


class Error(Exception):
    def __init__(self, value):
        self.value = value


class Binding:
    NVMLError = Error
    NVMLLibraryMismatchError = RuntimeError
    NVML_ERROR_FUNCTION_NOT_FOUND = 13
    NVML_ERROR_GPU_IS_LOST = 15
    NVML_ERROR_NO_PERMISSION = 4
    NVML_ERROR_NOT_FOUND = 6
    NVML_TEMPERATURE_GPU = 0
    NVML_CLOCK_GRAPHICS = 0
    NVML_CLOCK_MEM = 2

    def __init__(self):
        self.calls = []
        self.values = dict(
            Count=1, HandleByIndex=42, PciInfo=Record(busId=b"00000000:0A:00.0"),
            Name=b"NVIDIA Test", UtilizationRates=Record(gpu=35, memory=89),
            MemoryInfo=Record(used=2**31, total=2**33), PowerUsage=67350,
            Temperature=62, EncoderUtilization=(75, 100), FanSpeed=84, ClockInfo=1900,
            GraphicsRunningProcesses=[Record(pid=7, usedGpuMemory=120)],
            ComputeRunningProcesses=[Record(pid=7, usedGpuMemory=120), Record(pid=9, usedGpuMemory=800)],
            ProcessUtilization=[Record(pid=7, timeStamp=9999000, smUtil=20, encUtil=50, decUtil=2),
                                Record(pid=7, timeStamp=9998000, smUtil=60, encUtil=0, decUtil=0)])

    def __getattr__(self, key):
        def call(*args):
            field = key.removeprefix("nvmlDeviceGet")
            self.calls.append(field)
            value = self.values.get(field, Error(3))
            if isinstance(value, Error):
                raise value
            return value
        if key in ("nvmlInit", "nvmlShutdown"):
            self.values[key] = None
        return call


class Nvidia(unittest.TestCase):
    @patch("backend.gpu_backends.nvidia.time.time_ns", return_value=10_000_000_000)
    def test_process_access_loss_partial_support_and_recovery(self, clock):
        def detail():
            return self.pool.snapshot("gpu", str)

        self.assertTrue(detail()["rows"])
        saved = self.api.values.copy()
        self.api.values.update(ProcessUtilization=Error(4))
        self.assertEqual(detail()["rows"][0], ("7", 7, None, 120))
        self.api.values.update(GraphicsRunningProcesses=Error(4), ComputeRunningProcesses=Error(4),
                               PowerManagementLimit=120000, FanSpeedRPM=1530)
        self.pool.tick()
        denied = detail()
        self.assertEqual((denied["issue"], denied["rows"], denied["usage"]), ("gpu-permission", [], 35))
        self.assertFalse(denied["ready"])
        self.assertEqual((denied["engines"], denied["fan"], denied["cap"], denied["coreMHz"]),
                         ([("enc", 75)], 1530, 120, 1900))
        self.api.values.update(GraphicsRunningProcesses=[], ComputeRunningProcesses=[],
                               ProcessUtilization=Error(6))
        self.assertEqual(detail()["rows"], [])
        self.assertTrue(detail()["ready"])
        self.api.values.update(saved)
        self.assertEqual(detail()["rows"][0], ("7", 7, 50, 120))
        self.api.values["ProcessUtilization"] = Error(6)
        self.assertEqual(detail()["rows"][0][2], 50)

    def setUp(self):
        self.api = Binding()
        self.pool = GPUDevices.discover([("nvidia", lambda: nvidia.detect(self.api))])
        self.addCleanup(self.pool.close)
        self.pool.tick()

    def test_optional_sensors_and_driver_loss(self):
        card = self.pool.snapshot("gpuSummarySensors:0000:0a:00.0", str)
        self.assertEqual((card["usage"], card["watts"], card["history"]), (35, 67.3, [[35, 25]]))
        self.assertIsNone(card["fan"])
        self.assertNotIn("ProcessUtilization", self.api.calls)
        self.assertNotIn("FanSpeed", self.api.calls)
        self.api.values.update(FanSpeedRPM=0, Temperature=Error(3))
        self.pool.tick()
        self.assertEqual(self.pool.snapshot("gpuSummarySensors", str)["fan"], 0)
        self.api.values["MemoryInfo"] = Error(15)
        self.pool.tick()
        self.assertTrue(self.pool.snapshot("gpu", str)["unavailable"])
        self.pool.close()
        self.assertEqual(self.api.calls.count("nvmlShutdown"), 1)

    @patch("backend.gpu_backends.nvidia.time.time_ns")
    def test_process_samples_expire(self, clock):
        clock.return_value = 10_000_000_000
        detail = self.pool.snapshot("gpu", str)
        self.assertEqual(detail["rows"], [("7", 7, 50, 120), ("9", 9, None, 800)])
        self.assertEqual(detail["engines"], [("enc", 75)])
        self.api.values["ProcessUtilization"] = Error(6)
        clock.return_value += 3_000_000_000
        self.assertIsNone(self.pool.snapshot("gpu", str)["rows"][0][2])

    def test_detail_loss_does_not_mask_summary_or_look_like_warmup(self):
        old = self.api.values["GraphicsRunningProcesses"]
        self.api.values["GraphicsRunningProcesses"] = Error(15)
        result = self.pool.snapshot("gpu", str)
        self.assertEqual(result["issue"], "gpu-details")
        self.assertEqual(result["rows"], [])
        self.assertEqual(result["usage"], 35)
        self.api.values["GraphicsRunningProcesses"] = old
        self.assertFalse(self.pool.snapshot("gpu", str)["issue"])

    def test_old_driver_process_fallback(self):
        self.api.values.update(GraphicsRunningProcesses=Error(13),
                               GraphicsRunningProcesses_v2=[Record(pid=22, usedGpuMemory=234)])
        rows = self.pool.snapshot("gpu", str)["rows"]
        self.assertIn(("22", 22, None, 234), rows)

    def test_errors_and_partial_metrics(self):
        self.api.values["PciInfo"] = Error(4)
        self.assertEqual(nvidia.detect(self.api).issue, "gpu-permission")
        self.api.values["UtilizationRates"] = Error(3)
        self.pool.tick()
        self.assertIsNone(self.pool.snapshot("gpuSummary", str)["usage"])
        self.assertIsNone(nvidia.pci_key("not a PCI address"))
        with patch.object(nvidia, "present", return_value=True), patch.dict("sys.modules", pynvml=None):
            self.assertEqual(nvidia.detect().issue, "nvml-binding")
