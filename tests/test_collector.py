# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from backend.network import Traffic
import unittest
from unittest.mock import patch

from backend.collector import Collector
from backend.service import Monitor
from backend.gpu_backends import GPUManager


class Snapshots(unittest.TestCase):
    def test_missed_full_tick_does_not_publish_a_half_second_spike(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"eth0/device").mkdir(parents=True)
            cpu = [{"cpu": pair} for pair in ((0,0), (10,5), (15,10), (20,10), (25,15), (30,15))]
            with (patch("backend.network.Traffic", return_value=Traffic(root/"traffic.json")),
                  patch("backend.network.SYS", root),
                  patch("backend.network.interfaces", side_effect=[{"eth0":[n,0]} for n in (0,0,1024,2048)]),
                  patch("backend.system.cpu_times", side_effect=cpu),
                  patch("backend.collector.time.monotonic", return_value=100) as clock,
                  patch("dbus.service.Object.__init__", return_value=None)):
                source = Collector(gpu=GPUManager(None))
                monitor = Monitor(None, source)
                monitor.fast_until = 103
                monitor.tick()
                clock.return_value += .5
                monitor.tick()
                clock.return_value += .5
                with patch("backend.system.mem_info", side_effect=KeyError()), self.assertLogs(level="ERROR"):
                    monitor.tick()
                clock.return_value += .5
                monitor.tick()
                self.assertEqual(len(source.history), 1)
                clock.return_value += .5
                monitor.tick()
                self.assertEqual(len(source.history), 2)
                self.assertEqual((source.history[-1][0], source.history[-1][2]), (50, 1024))
                source.close()

    def test_failed_proc_read_preserves_sampling_baselines(self):
        with (patch("backend.collector.Network"), patch("backend.collector.time.monotonic") as clock,
              patch("backend.system.cpu_times", side_effect=[{"cpu": (0,0)}, {"cpu": (10,5)},
                    {}, {"cpu": (20,15)}, {"cpu": (40,20)}])):
            clock.return_value = 100
            source = Collector(gpu=GPUManager(None))
            source.network.rates = source.network.history_rates = [0, 0]
            source.tick()
            clock.return_value += 1
            with self.assertRaises(OSError):
                source.tick()
            clock.return_value += 1
            with patch("backend.system.mem_info", side_effect=KeyError()), self.assertRaises(KeyError):
                source.tick()
            clock.return_value += 1
            source.tick()
            self.assertEqual(source.system.cpu, 50)
            source.network.tick.assert_called_with(103, 3, False)

    def test_first_tick_survives_broken_traffic_state(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"traffic.json"
            path.write_text("null")
            with patch("backend.network.Traffic", return_value=Traffic(path)):
                source = Collector(gpu=GPUManager(None))
                source.tick()
                self.assertTrue(source.snapshot("cpuSummary"))
                self.assertTrue(source.snapshot("ramSummary"))
                self.assertIn("down", source.snapshot("compact"))
                self.assertTrue(source.snapshot("gpuSummary")["unavailable"])
                source.close()

    def test_panel_graphs_are_lightweight(self):
        with patch("backend.collector.Network"):
            source = Collector(gpu=GPUManager(None))
            source.network.rates = source.network.history_rates = [0, 0]
            with patch.object(source.system.processes, "sample") as processes:
                source.tick()
                source.history.extend([[i, 2*i, 0, 0] for i in range(30)])
                source.system.temp = None
                cpu = source.snapshot("cpuSummary")
                ram = source.snapshot("ramSummary")
                self.assertEqual(cpu["history"], [[i] for i in range(5, 30)])
                self.assertEqual(ram["history"], [[2*i] for i in range(5, 30)])
                self.assertEqual(cpu["cpu"], source.snapshot("compact")["cpu"])
                self.assertIsNone(cpu["temp"])
                self.assertEqual(ram["used"], source.system.memory["used"])
                self.assertEqual(ram["available"], source.system.memory["available"])
                with patch("backend.system.read", return_value="cpu MHz : 3700\ncpu MHz : 4100") as read:
                    source.snapshot("cpuSummary")
                    read.assert_not_called()
                    for _ in range(2):
                        self.assertEqual(source.snapshot("cpuSummary:frequency")["ghz"], 3.9)
                    read.assert_called_once_with("/proc/cpuinfo")
                processes.assert_not_called()
                source.close()

    def test_sparse_cpu_ids_and_hotplug(self):
        from backend.system import System
        def stat(lines):
            return "cpu 1 0 0 1 0\n"+"\n".join(
                f"cpu{idx} {busy} 0 0 {idle} 0" for idx, busy, idle in lines)
        samples = [stat([(0, 10, 10), (2, 100, 20)]), stat([(0, 10, 20), (2, 110, 20)]),
                   stat([(1, 300, 1), (2, 110, 30)]), stat([(0, 12, 22), (1, 305, 6)])]
        with (patch("backend.system.read", side_effect=samples),
              patch("backend.system.mem_info"), patch("backend.system.temperature_path", return_value=None),
              patch.object(System, "frequency"), patch("backend.system.Processes.sample", return_value=[])):
            system = System()
            for ids, usage in (([0, 2], [0, 100]), ([1, 2], [None, 0]), ([0, 1], [None, 50])):
                system.tick()
                data = system.snapshot("cpu")
                self.assertEqual((data["coreIds"], data["cores"]), (ids, usage))

    def test_fast_refresh_preserves_whole_intervals(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"eth0/device").mkdir(parents=True)
            totals = [{"eth0": [n, 0]} for n in (0, 1024, 1024, 1024, 2048, 2304)]
            cpu = [{"cpu": item} for item in ((0,0),(10,10),(15,10),(20,15),(22,17),(30,17),(40,27))]
            with (patch("backend.network.Traffic", return_value=Traffic(root/"traffic.json")),
                  patch("backend.network.SYS", root),
                  patch("backend.network.interfaces", side_effect=totals),
                  patch("backend.system.cpu_times", side_effect=cpu),
                  patch("backend.collector.time.monotonic", return_value=1000) as clock):
                source = Collector(gpu=GPUManager(None))
                for ms, fast in ((0, False), (500, True), (1000, False),
                                 (1200, True), (2000, False), (3000, False)):
                    clock.return_value = 1000 + ms/1000
                    source.tick(intermediate=fast)
                    if ms == 500:
                        self.assertEqual(source.snapshot("compact")["down"], 2048)
                        self.assertEqual(source.snapshot("compact")["cpu"], 100)
                self.assertEqual(source.snapshot("cpuSummary")["history"], [[0], [50], [80], [0]])
                with patch.object(source.network.processes, "snapshot", return_value=([], [0, 0])):
                    for mode in ("net", "net:all", "net:if:eth0"):
                        self.assertEqual(source.snapshot(mode)["history"],
                                         [[0, 0], [1024, 0], [1024, 0], [256, 0]])
                source.close()

    def test_compact_and_on_demand_modes(self):
        with patch("backend.collector.Network") as network:
            source = Collector(gpu=GPUManager(None))
            source.network.rates = source.network.history_rates = [123, 456]
            source.network.snapshot.return_value = {"rows": []}
            with patch.object(source.system.processes, "sample", return_value=[]) as processes:
                source.tick()
                source.tick()
                compact = source.snapshot("compact")
                self.assertTrue(source.snapshot("gpu")["unavailable"])
                self.assertEqual(source.snapshot("gpuSummary")["issue"], "gpu-offline")
                self.assertEqual(set(compact), {"cpu", "ram", "down", "up"})
                self.assertEqual(compact["up"], 456)
                network.return_value.snapshot.assert_not_called()
                processes.assert_not_called()
                for mode in ("cpu", "ram", "net"):
                    data = json.loads(json.dumps(source.snapshot(mode)))
                    self.assertEqual(len(data["history"]), 2)
                    expected = [123, 456] if mode == "net" else [compact[mode]]
                    self.assertEqual(data["history"][-1], expected)
                self.assertEqual(source.snapshot("unknown"), {})
                source.network.rates = source.network.history_rates = [1, 2]
                source.subtick()
                self.assertEqual(source.snapshot("compact")["down"], 1)
                self.assertEqual(len(source.history), 2)
                source.close()
                source.network.close.assert_called_once()
