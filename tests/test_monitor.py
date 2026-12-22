# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend.network import Network, ProcessNetwork, Traffic, delta, interfaces
from backend.system import usage, mem_info


class ProcessTraffic(unittest.TestCase):
    def setUp(self):
        self.source = ProcessNetwork()
        activate = patch.object(self.source, "activate")
        activate.start()
        self.addCleanup(activate.stop)
        timer = patch("backend.network.time.monotonic", return_value=100)
        self.clock = timer.start()
        self.addCleanup(timer.stop)

    def feed(self, data):
        self.assertTrue(self.source.consume(BytesIO(data), 0))

    def test_unattributed_is_separate_from_named_processes(self):
        # Mixed and server-only intervals from the RC1 regression.
        self.feed(b"12:04:06|PID|-1|IN|658080|OUT|658080\n12:04:06|PID|4866|IN|133")
        self.feed(b"196|OUT|133128\n")
        with patch("backend.network.process_name", return_value="server") as lookup:
            self.assertEqual(self.source.snapshot(), ([["server", 4866, 133196, 133128]], [658080, 658080]))
            self.feed(b"12:04:07|PID|-1|IN|1316160|OUT|1316160\n12:04:07|PID|4866|IN|0|OUT|0\n")
            self.assertEqual(self.source.snapshot(), ([], [1316160, 1316160]))
            lookup.assert_called_once_with(4866)

    def test_unresolved_and_nonpositive_pids_add_once_per_direction(self):
        self.feed(b"12:05:01|PID|-1|IN|10|OUT|0\n12:05:01|PID|0|IN|0|OUT|3\n"
                  b"12:05:01|PID|31|IN|7|OUT|5\n12:05:01|PID|-1|IN|10|OUT|0\n"
                  b"12:05:01|PID|32|IN|bad|OUT|7\n12:05:01|PID|33|IN|-8|OUT|0\n")
        with patch("backend.network.process_name", return_value="") as lookup:
            self.assertEqual(self.source.snapshot(), ([], [17, 8]))
            lookup.assert_called_once_with(31)

    def test_unattributed_clears_on_idle_new_interval_and_timeout(self):
        self.feed(b"12:05:01|PID|-1|IN|30|OUT|10\n12:05:02\n")
        self.assertEqual(self.source.snapshot(), ([], [0, 0]))
        self.feed(b"12:05:03|PID|-1|IN|2|OUT|1\n12:05:04|PID|1|IN|0|OUT|0\n")
        self.assertEqual(self.source.snapshot(), ([], [0, 0]))
        self.feed(b"12:05:05|PID|-1|IN|0|OUT|22\n")
        self.assertEqual(self.source.snapshot(), ([], [0, 22]))
        self.clock.return_value += 3
        self.assertEqual(self.source.snapshot(), ([], [0, 0]))


class Counters(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name)/"counters"
        self.c = Traffic(self.file)

    def sample(self, date, pair):
        return self.c.update({"eth0":pair},datetime.fromisoformat(date),1)

    def test_malformed_storage_is_preserved_and_sampling_recovers(self):
        self.sample("2026-12-19", [40, 10])
        state = self.c.state
        for invalid in (None, [], {"date": None}, dict(state, today=3), dict(state, by_today=[]),
                        dict(state, last={"eth0": [0]}), dict(state, by_month={"eth0": [0, True]})):
            raw = json.dumps(invalid).encode()
            self.file.write_bytes(raw)
            self.c = Traffic(self.file)
            self.sample("2026-12-19", [42, 12])
            self.sample("2026-12-19", [45, 19])
            self.c.save()
            self.assertEqual(Traffic(self.file).cumulative("today", ""), [3, 7])
            self.assertIn(raw, [p.read_bytes() for p in self.file.parent.glob("traffic.invalid-*")])

    def test_failed_backup_keeps_original_on_close(self):
        self.file.write_bytes(b"invalid")
        with patch("backend.network.NamedTemporaryFile", side_effect=PermissionError):
            self.c = Traffic(self.file)
        self.sample("2026-12-19", [50, 1])
        self.c.save()
        self.assertEqual(self.file.read_bytes(), b"invalid")

    def test_unpadded_dates_preserve_daily_and_monthly_totals(self):
        self.sample("2026-01-02", [12, 50])
        self.sample("2026-01-02", [22, 70])
        self.c.state["date"] = "2026-1-2"
        self.c.save()
        self.c = Traffic(self.file)
        self.sample("2026-01-02", [22, 70])
        self.assertEqual(self.c.state["date"], "2026-01-02")
        self.assertEqual(self.c.state["today"], [10, 20])
        self.assertEqual(self.c.state["month"], [10, 20])

    def test_restart(self):
        self.sample("2026-12-19",[5000,100])
        self.assertEqual(self.c.state["today"],[0,0])
        self.sample("2026-12-19",[5200,102])
        self.c.save()
        self.c = Traffic(self.file)
        self.assertEqual(self.sample("2026-12-19",[5300,104])["eth0"],[0,0])
        self.assertEqual(self.c.state["today"],[300,4])
        self.c.boot="another boot"
        self.sample("2026-12-19",[600,200])
        self.assertEqual(self.c.state["today"],[300,4])

    def test_rollover(self):
        self.sample("2026-12-30",[5000,100])
        self.sample("2026-12-30",[5200,120])
        self.sample("2026-12-31",[5300,140])
        self.assertEqual(self.c.state["today"],[100,20])
        self.assertEqual(self.c.state["month"],[300,40])
        self.sample("2027-01-01",[5400,150])
        self.assertEqual(self.c.state["today"],[100,10])
        self.assertEqual(self.c.state["month"],[100,10])

    def test_per_device_rollover_and_legacy_state(self):
        self.sample("2026-12-30", [10, 20])
        self.sample("2026-12-30", [30, 22])
        for field in ("by_today", "by_month"):
            self.c.state.pop(field)
        def update(date, rx):
            self.c.update({"eth0": [rx, 22], "br0": [rx*2, 0]},
                          datetime.fromisoformat(date), 1, {"eth0"})
        update("2026-12-30", 40)
        update("2026-12-31", 50)
        self.c.save()
        self.c = Traffic(self.file)
        self.assertEqual(self.c.cumulative("today", "all"), [30, 0])
        self.assertEqual(self.c.cumulative("month", "if:br0"), [20, 0])
        self.assertEqual(self.c.cumulative("month", "if:eth0"), [20, 0])
        self.assertEqual(self.c.cumulative("month", ""), [40, 2])
        self.assertEqual(self.c.cumulative("month", "all"), [60, 2])
        update("2027-01-01", 60)
        self.assertEqual(self.c.cumulative("month", "all"), [30, 0])

    def test_device_summary_and_details(self):
        sys = Path(self.tmp.name)
        (sys/"eth0"/"device").mkdir(parents=True)
        (sys/"eth0"/"speed").write_text("2500")
        (sys/"br0").mkdir()
        with patch("backend.network.SYS", sys), patch("backend.network.interfaces") as discover:
            net = Network()
            net.traffic = self.c
            discover.return_value = {"eth0": [50, 20], "br0": [100, 10]}
            net.tick(0, 1)
            discover.return_value = {"eth0": [52, 24], "br0": [110, 12]}
            net.tick(1, .5, intermediate=True)
            self.assertEqual(net.rates, [4, 8])
            self.assertEqual(len(net.history), 1)
            discover.return_value = {"eth0": [54, 28], "br0": [120, 14]}
            net.tick(2, .5)
            with patch.object(net.processes, "snapshot", return_value=([], [1200, 40])) as processes:
                self.assertEqual(net.snapshot("if:br0", True), dict(down=20, up=4))
                self.assertEqual(net.snapshot("all", True), dict(down=24, up=12))
                self.assertEqual(len(net.catalog()["devices"]), 2)
                self.assertTrue(net.snapshot("if:../absent")["unavailable"])
                processes.assert_not_called()
                self.assertEqual(net.snapshot()["speed"], 2500)
                for scope in ("", "all", "if:br0"):
                    self.assertEqual(net.snapshot(scope)["unattributed"], [1200, 40])
                self.assertEqual(net.snapshot("if:br0")["history"], [[0, 0], [20, 4]])
                self.assertEqual(net.snapshot("all")["totals"], [174, 42])
                self.assertEqual(net.snapshot("all")["today"], [24, 12])
                discover.return_value = {"eth0": [100, 200]}
                net.tick(7, 5)
                self.assertTrue(net.snapshot("if:br0")["unavailable"])
                self.assertEqual(len(net.snapshot("all")["history"]), 1)

    def test_interface_removed_after_fast_sample(self):
        root = self.file.parent
        (root/"eth0/device").mkdir(parents=True)
        samples = [{"eth0": [1, 0]}, {"eth0": [1048577, 5]}, {}, {}]
        with patch("backend.network.SYS", root), patch("backend.network.interfaces", side_effect=samples):
            net = Network()
            net.traffic = self.c
            net.tick(1, 1)
            net.tick(1.5, .5, intermediate=True)
            net.tick(2, .5)
            self.assertEqual(net.history_rates, [1048576, 5])
            self.assertEqual(net.history[-1]["eth0"], net.history_rates)
            self.assertEqual(net.traffic.cumulative("today", ""), net.history_rates)
            self.assertEqual(net.rates, [0, 0])
            net.tick(3, 1)
            self.assertEqual(net.history_rates, [0, 0])

    def test_rates(self):
        self.assertEqual(delta([100,300],[800,200]),[100,100])
        self.assertEqual(usage((500,300),(400,210)),10)
        self.assertEqual(usage((500,300),(500,300)),0)
        self.assertLessEqual(mem_info()["percent"],100)
        self.assertNotIn("lo",interfaces())

if __name__ == "__main__":
    unittest.main()
