# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend.gpu_backends import GPUDevices, intel

PCI = "0000:03:00.0"
SECOND = 1_000_000_000


def raw(driver, cid, data):
    return f"drm-driver: {driver}\ndrm-pdev: {PCI}\ndrm-client-id: {cid}\n{data}"


def client(driver, data, pid=40):
    return intel.parse_client(raw(driver, 1, data), PCI, driver, pid)[1]


class Counters(unittest.TestCase):
    def test_i915_busiest_class_and_shared_memory(self):
        def sample(ns):
            return client("i915", f"""drm-engine-render: {ns} ns
drm-engine-video-enhance: {ns*2} ns
drm-engine-capacity-video-enhance: 4
drm-engine-copy: {ns*3} ns
drm-resident-system0: 7 KiB
drm-total-system0: 50 MiB""")
        before = {1: sample(30), 2: sample(15)}
        after = {1: sample(100000030), 2: sample(50000015)}
        usage, used, shared, rows, engines = intel.estimate(after, before, SECOND)
        self.assertEqual((usage, used, shared), (45, 14336, True))
        self.assertEqual(rows, [(40, 45, 14336)])
        self.assertEqual(dict(engines), {"gfx": 15, "enhance": 7.5, "dma": 45})

    def test_xe_uses_device_clock_and_local_regions(self):
        def sample(clock, busy):
            return client("xe", f"""drm-cycles-vcs: {busy}
drm-total-cycles-vcs: {clock}
drm-engine-capacity-vcs: 2
drm-cycles-ccs: 168
drm-resident-system: 8 MiB
drm-resident-vram0: 1234 B
drm-resident-vram1: 3 KiB""")
        usage, used, shared, rows, engines = intel.estimate(
            {1: sample(3000, 1050)}, {1: sample(1000, 50)}, SECOND)
        self.assertEqual((usage, used, shared, engines), (25, 4306, False, [("video", 25)]))
        self.assertEqual(rows, [(40, 25, 4306)])
        for old in (sample(3000, 100), sample(1000, 1100), sample(4000, 100)):
            self.assertIsNone(intel.estimate({1: sample(3000, 1050)}, {1: old}, SECOND)[0])

    def test_transient_counter_regression_and_new_clock(self):
        for xe in (False, True):
            previous = {}
            loads = []
            for i, ms in enumerate((900, 100, 900, 1000), start=1):
                total = i * SECOND if xe else None
                current = {1: intel.Client(3, None, 0, {"gfx": (ms*10**6, total, 1)})}
                loads.append(intel.estimate(current, previous, SECOND)[0])
                previous = current
            self.assertEqual(loads, [None, None, 0, 10])
        reset = {1: intel.Client(3, None, 0, {"gfx": (0, 0, 1)})}
        self.assertIsNone(intel.estimate(reset, previous, SECOND)[0])
        next_frame = {1: intel.Client(3, None, 0, {"gfx": (100000000, SECOND, 1)})}
        self.assertEqual(intel.estimate(next_frame, reset, SECOND)[0], 10)

    def test_invalid_or_reused_descriptors_and_missing_data(self):
        one = raw("i915", 8, "drm-engine-render: 1000 ns")
        for invalid in ("", one.replace(PCI, "other"), one.replace("i915", "xe"),
                        one.replace("client-id: 8", "client-id:")):
            self.assertIsNone(intel.parse_client(invalid, PCI, "i915", 1))
        with patch.object(intel, "read", side_effect=[one, one, ""]):
            _, _, clients = intel.collect({}, PCI, "i915", [(11, "4"), (12, "5"), (13, "6")])
        self.assertEqual(list(clients), ["8"])
        self.assertEqual(clients["8"].pid, 11)
        missing = client("i915", "drm-resident-system0: ?\ndrm-engine-render: ? ns")
        self.assertEqual(intel.estimate({1: missing}, {}, SECOND)[:2], (None, None))

    def test_gaps_pid_changes_and_new_clients_have_no_delta(self):
        card = client("i915", "drm-engine-render: 2000000000 ns\ndrm-resident-local0: 0")
        old = client("i915", "drm-engine-render: 0 ns", 21)
        for before, duration in (({}, SECOND), ({1: old}, SECOND), ({1: card}, 5*SECOND)):
            usage, used, shared, rows, engines = intel.estimate({1: card}, before, duration)
            self.assertEqual((usage, used, shared), (None, 0, False))
            self.assertEqual(engines, [("gfx", None)])
        self.assertEqual(intel.estimate({1: card}, {1: card}, SECOND)[0], 0)


class IntelDevices(unittest.TestCase):
    def test_delayed_polls_and_scans_do_not_advance_history_on_subticks(self):
        for driver in ("i915", "xe"):
            for start, delay, lag in ((0, 0, 200), (1, 150, 0)):
                with self.subTest(driver=driver, start=start), tempfile.TemporaryDirectory() as folder:
                    path = Path(folder)/"card1"
                    (path/"device/driver").mkdir(parents=True)
                    card = intel.Intel(path, driver)
                    pool = GPUDevices.discover([("intel", lambda: intel.Discovery([card]))])

                    def collect(*args):
                        stamp = clock.return_value + delay*10**6
                        busy = stamp//SECOND*(SECOND//2) + min(stamp % SECOND, SECOND//2)
                        total = stamp if driver == "xe" else None
                        return stamp, [], {1: intel.Client(4, None, 0, {"gfx": (busy, total, 1)})}

                    with (patch.object(intel.time, "monotonic_ns") as clock,
                          patch.object(intel, "collect", side_effect=collect)):
                        try:
                            for i in range(19):
                                clock.return_value = 10*SECOND + i*SECOND//2
                                pool.tick(intermediate=bool(i%2))
                                if card.pending:
                                    card.pending.result(timeout=2)
                                if i >= start:
                                    clock.return_value += lag*10**6
                                    data = pool.snapshot("gpuSummary", str)
                                    card.pending.result(timeout=2)
                            self.assertEqual(data["history"], [[50]]*7)
                        finally:
                            card.close()

    def test_alternating_load_uses_whole_intervals_across_refresh_changes(self):
        for driver in ("i915", "xe"):
            for phase in (0, 1):
                with self.subTest(driver=driver, phase=phase), tempfile.TemporaryDirectory() as folder:
                    path = Path(folder)/"card1"
                    (path/"device/driver").mkdir(parents=True)
                    card = intel.Intel(path, driver)
                    pool = GPUDevices.discover([("intel", lambda: intel.Discovery([card]))])
                    with (patch.object(intel.time, "monotonic_ns") as clock,
                          patch.object(intel, "find_handles", return_value=[(4, "5")]),
                          patch.object(intel, "read") as info):
                        try:
                            live = []
                            for i in (0, 1, 2, 3, 4, 6, 8, 9, 10, 11, 12):
                                clock.return_value = 10*SECOND + i*SECOND//2
                                ns = (i+phase)//2 * (SECOND//2)
                                field = (f"drm-engine-render: {ns} ns" if driver == "i915" else
                                         f"drm-cycles-rcs: {ns}\ndrm-total-cycles-rcs: {clock.return_value}")
                                info.return_value = raw(driver, 1, field).replace(PCI, card.pci)
                                pool.tick(intermediate=bool(i%2))
                                data = pool.snapshot("gpuSummary", str)
                                live.append(data["usage"])
                                card.pending.result(timeout=2)
                            self.assertEqual(data["history"], [[50]]*5)
                            self.assertTrue({0, 50, 100}.issubset(live))
                            pool.tick(reset=True)
                            self.assertEqual(pool.snapshot("gpuSummary", str)["history"], [])
                        finally:
                            card.close()

    def test_demand_sampling_cache_and_timeout(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root/"card2"
            path.mkdir()
            device = root/PCI
            (device/"drm/renderD129").mkdir(parents=True)
            (device/"drivers/i915").mkdir(parents=True)
            (device/"driver").symlink_to(device/"drivers/i915")
            (path/"device").symlink_to(device)
            (path/"gt_act_freq_mhz").write_text("720")
            (device/"hwmon/hwmon3").mkdir(parents=True)
            (device/"hwmon/hwmon3/temp1_input").write_text("45000")
            pool = GPUDevices.discover([("intel", lambda: intel.detect(root))])
            self.addCleanup(pool.close)
            card = pool.cards[PCI].backend
            self.assertEqual(pool.status, {"intel": "ok"})
            with (patch.object(intel.time, "monotonic_ns", return_value=10*SECOND) as now,
                  patch.object(intel, "find_handles", return_value=[(7, "5")]) as scan,
                  patch.object(intel, "read") as info):
                info.return_value = raw("i915", 7, "drm-engine-render: 50 ns")
                pool.tick()
                self.assertTrue(pool.snapshot("gpuDevices", str)["devices"][0]["experimental"])
                self.assertIsNone(card.pending)
                pool.snapshot("gpuSummary:"+PCI, str)
                card.pending.result(timeout=2)
                info.return_value = raw("i915", 7, "drm-engine-render: 250000050 ns")
                now.return_value += SECOND
                pool.tick()
                self.assertIsNone(pool.snapshot("gpuSummary", str)["usage"])
                card.pending.result(timeout=2)
                scan.assert_called_once_with({"/dev/dri/renderD129"})
                now.return_value += SECOND
                pool.tick()
                data = pool.snapshot("gpu", str)
                self.assertEqual(data["rows"], [("7", 7, 25, None)])
                self.assertTrue(data["estimated"])
                self.assertEqual((data["temp"], data["coreMHz"], data["history"]), (45, 720, [[25]]))
                now.return_value += 7*SECOND
                pool.tick()
                self.assertIsNone(card.pending)
                self.assertIsNone(pool.cards[PCI].current.usage)
                (path/"device").unlink()
                pool.tick()
                self.assertTrue(pool.snapshot("gpuSummary", str)["unavailable"])
