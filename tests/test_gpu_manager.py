import json
import unittest
from unittest.mock import Mock

from backend.gpu_backends import GPUManager
from backend.gpu_backends.api import Backend, Details, Sample


class GPUContract(unittest.TestCase):
    def setUp(self):
        self.driver = Mock(spec=Backend)
        self.gpu = GPUManager(self.driver)
        self.driver.sample.return_value = Sample("A", 42, 4, 16, watts=17)
        self.driver.details.return_value = Details()

    def test_probe_order_and_no_device(self):
        broken = Mock(side_effect=PermissionError)
        unused = Mock()
        result = GPUManager.detect([broken, lambda: None, lambda: self.driver, unused])
        self.assertIs(result.backend, self.driver)
        unused.assert_not_called()
        missing = GPUManager.detect([broken])
        missing.tick()
        self.assertEqual(missing.summary(), {})
        self.assertTrue(missing.snapshot(str)["unavailable"])

    def test_windows_and_on_demand_details(self):
        self.driver.sample.side_effect = [Sample("A", i, 4, 16, watts=17) for i in range(65)]
        for _ in range(65):
            self.gpu.tick()
        summary = self.gpu.summary()
        self.driver.details.assert_not_called()
        self.assertEqual(summary["history"], [[i, 25] for i in range(40, 65)])
        self.assertEqual(summary["watts"], 17)
        self.assertIsNone(summary["temp"])
        self.driver.details.return_value = Details(
            rows=[("test", 3, 8, 100)], engines=[("3D", 8)], ready=True, core_mhz=1500)
        detail = json.loads(json.dumps(self.gpu.snapshot(str)))
        self.assertEqual(detail["history"], [[i, 25] for i in range(5, 65)])
        self.assertEqual(detail["coreMHz"], 1500)
        self.assertEqual(detail["rows"][0], ["test", 3, 8, 100])
        self.driver.details.assert_called_once_with(str)

    def test_partial_metrics_and_device_loss(self):
        self.gpu.tick()
        self.driver.sample.return_value = Sample("A", 12, shared=True)
        self.gpu.tick()
        self.assertEqual(self.gpu.summary()["history"], [[12]])
        self.driver.details.side_effect = PermissionError
        self.assertEqual(self.gpu.snapshot(str)["rows"], [])
        self.driver.sample.side_effect = OSError
        self.gpu.tick()
        self.assertEqual(self.gpu.summary(), {})
        self.driver.reset.assert_called_once()
        self.driver.sample.side_effect = None
        self.gpu.tick()
        self.gpu.tick(reset=True)
        self.assertEqual(self.gpu.summary()["history"], [[12]])
        self.assertEqual(self.driver.reset.call_count, 2)

    def test_invalid_usage(self):
        for bad in (float("nan"), -1, 101):
            self.driver.sample.return_value = Sample("A", bad)
            self.gpu.tick()
            self.assertEqual(self.gpu.summary(), {})
