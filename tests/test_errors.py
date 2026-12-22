# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend.gpu_backends import amdgpu, GPUDevices
from backend.network import ProcessNetwork


class Availability(unittest.TestCase):
    def test_unknown_driver_and_missing_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(amdgpu.unavailable_reason(root), "gpu-absent")
            device = root/"card0/device"
            device.mkdir(parents=True)
            self.assertEqual(amdgpu.unavailable_reason(root), "gpu-unsupported")
            (device/"driver").symlink_to(root/"amdgpu")
            self.assertEqual(amdgpu.unavailable_reason(root), "gpu-counters")
            with patch.object(Path, "read_text", side_effect=PermissionError):
                self.assertEqual(amdgpu.unavailable_reason(root), "gpu-permission")
        source = GPUDevices({}, reason="gpu-unsupported")
        for query in ("gpu", "gpuSummary", "gpuSummarySensors"):
            self.assertEqual(source.snapshot(query, str)["issue"], "gpu-unsupported")
            self.assertEqual(source.snapshot(query+":absent", str)["issue"], "gpu-selected")

    def test_helper_starts_once_with_backoff(self):
        for exc, code in [(PermissionError, "helper-permission"), (FileNotFoundError, "helper-missing"),
                          (OSError, "helper-failed")]:
            source = ProcessNetwork()
            with patch("backend.network.subprocess.Popen", side_effect=exc) as start:
                self.assertEqual(source.snapshot(), ([], [0, 0]))
                self.assertEqual(source.issue, code)
                source.snapshot()
                start.assert_called_once()
