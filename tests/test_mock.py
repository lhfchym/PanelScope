# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import unittest
from unittest.mock import Mock

from tools.mock import GIB, PROFILES, SCENARIOS, MockCollector, MockGPU


class MockTests(unittest.TestCase):
    def test_all_snapshots(self):
        source = MockCollector()
        before = source.snapshot("compact")
        source.tick()
        compact = source.snapshot("compact")
        self.assertNotEqual(before, compact)
        for mode in ("cpu", "ram", "net", "gpu"):
            detail = json.loads(json.dumps(source.snapshot(mode), allow_nan=False))
            self.assertEqual(len(detail["history"]), 60)
            self.assertGreater(len(detail["rows"]), 5)
            if mode == "net":
                self.assertEqual(detail["history"][-1], [compact["down"], compact["up"]])
            elif mode == "gpu":
                self.assertEqual(detail["history"][-25:], source.snapshot("gpuSummary")["history"])
            else:
                self.assertEqual(detail["history"][-1], [compact[mode]])
                summary = source.snapshot(mode+"Summary")
                self.assertEqual(summary[mode], compact[mode])
                self.assertEqual(summary["history"], detail["history"][-25:])
                field = "temp" if mode == "cpu" else "used"
                self.assertEqual(summary[field], detail[field])
                if mode == "cpu":
                    self.assertEqual(source.snapshot("cpuSummary:frequency")["ghz"], detail["ghz"])
                else:
                    self.assertEqual(summary["available"], detail["available"])

    def test_profiles_and_scenarios(self):
        for profile in PROFILES:
            for scenario in SCENARIOS:
                with self.subTest(profile=profile, scenario=scenario):
                    source = MockCollector(profile, scenario)
                    detail = source.snapshot("gpu")
                    if scenario == "unavailable":
                        self.assertTrue(detail["unavailable"])
                        self.assertEqual(source.snapshot("gpuSummary")["issue"], "gpu-offline")
                        self.assertTrue(source.snapshot("cpu")["rows"])
                        continue
                    self.assertTrue(detail["ready"])
                    self.assertEqual(detail["shared"], profile == "intel")
                    self.assertTrue(all(0 <= v <= 100 for r in detail["history"] for v in r))
                    if scenario == "full":
                        self.assertEqual(detail["usage"], 100)
                    if scenario == "memory-full":
                        self.assertEqual(detail["used"], detail["total"])
                    if scenario == "missing-sensors":
                        for field in ("temp", "hot", "watts", "fan", "memTemp", "cap", "coreMHz"):
                            self.assertIsNone(detail[field])
                        panel = source.snapshot("gpuSummarySensors")
                        for field in ("temp", "hot", "watts", "fan", "coreMHz"):
                            self.assertIsNone(panel[field])
                    if scenario == "dual":
                        other = MockCollector(profile, scenario, 1).snapshot("gpu")
                        self.assertNotEqual(other["name"], detail["name"])
                        self.assertNotEqual(other["shared"], detail["shared"])

    def test_does_not_query_real_processes(self):
        resolve = Mock()
        backend = MockGPU("intel")
        self.assertEqual(backend.sample().total, 8*GIB)
        self.assertTrue(backend.details(resolve).rows)
        resolve.assert_not_called()

    def test_device_selection_is_per_request(self):
        source = MockCollector("amd", "dual")
        self.assertEqual([v["key"] for v in source.snapshot("gpuDevices")["devices"]], ["mock0", "mock1"])
        self.assertTrue(source.snapshot("gpu:mock1")["shared"])
        self.assertFalse(source.snapshot("gpuSummary:mock0")["shared"])
        intel = source.snapshot("gpuSummarySensors:mock1")
        self.assertTrue(intel["shared"])
        self.assertIsNone(intel["fan"])
        self.assertGreater(intel["coreMHz"], 0)
        self.assertEqual(source.snapshot("gpuSummarySensors:absent")["issue"], "gpu-selected")
        self.assertFalse(source.snapshot("gpu")["shared"])
        self.assertEqual(source.snapshot("gpuSummary:absent")["issue"], "gpu-selected")
        self.assertTrue(source.snapshot("gpu:absent")["unavailable"])
