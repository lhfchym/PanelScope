# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest
from unittest.mock import patch
from backend.gpu_backends.amd_clients import calculate, collect_clients, parse_client
from backend.gpu_backends import amdgpu, GPUManager
from pathlib import Path
from tempfile import TemporaryDirectory

PCI="0000:08:00.0"
SAMPLE=f"""drm-driver: amdgpu
drm-pdev: {PCI}
drm-client-id: 11
drm-resident-vram: 1234 KiB
drm-memory-vram: 4567 KiB
drm-engine-gfx: 50000000 ns
drm-engine-compute: 22000000 ns
drm-engine-enc: 201000000 ns
"""


class Clients(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_client(SAMPLE,PCI),("11",1234*1024,
            {"gfx":50000000,"compute":22000000,"enc":201000000}))
        self.assertIsNone(parse_client(SAMPLE,"0000:09:00.0"))
        self.assertIsNone(parse_client("pos: 0",PCI))

    def test_fd_aliases(self):
        with patch("backend.gpu_backends.amd_clients.read",return_value=SAMPLE):
            snap=collect_clients(PCI,[(55,"1"),(55,"2"),(56,"4")])
        self.assertEqual(len(snap),1)
        self.assertEqual(snap["11"][0],55)

    def test_missing_allocation_is_not_a_zero_or_partial_sum(self):
        raw = "\n".join(line for line in SAMPLE.splitlines() if "vram" not in line)
        for region in ("vram", "gtt"):
            cid, size, counters = parse_client(raw, PCI, region)
            self.assertIsNone(size)
            self.assertEqual(parse_client(raw+f"\ndrm-memory-{region}: 0 KiB", PCI, region)[1], 0)
            current = {cid: (20, size, counters)}
            before = {cid: (20, None, {"gfx": 0})}
            for data in (current, dict(current, second=(20, 123, {})),
                         {"second": (20, 123, {}), **current}):
                self.assertEqual(calculate(data, before, 10**9, False)[0], [(20, 5, None)])

    def test_unified(self):
        cid,vram,engines=parse_client(SAMPLE,PCI)
        snap={cid:(22,vram,engines)}
        rows,totals=calculate(snap,{cid:(22,0,{"gfx":10000000,"enc":1000000,"compute":0})},10**9,True)
        self.assertEqual(totals,{"gfx":4,"compute":2.2,"video":20})
        self.assertEqual(rows,[(22,20,vram)])
        self.assertEqual(calculate(snap,{},10**9,True)[0],[(22,None,vram)])

    def test_transient_regression_does_not_recount_work(self):
        old = {}
        loads = []
        for ms in (900, 100, 900, 1000):
            current = {"a": (2, 10, {"gfx": ms*10**6})}
            _, totals = calculate(current, old, 10**9, False)
            loads.append(totals.get("gfx"))
            old = current
        self.assertEqual(loads, [None, 0, 0, 10])
        self.assertFalse(calculate({"a": (3, 0, {"gfx": 2*10**9})}, old, 10**9, False)[1])

    def test_counter_reset_and_parallel_engines(self):
        prev={"a":(2,0,{"gfx":90000000,"dec":0}),"b":(2,0,{"enc":0})}
        now={"a":(2,123,{"gfx":100,"dec":200000000}),"b":(2,40,{"enc":300000000})}
        rows,eng=calculate(now,prev,10**9,False)
        self.assertEqual(eng,{"gfx":0,"dec":20,"enc":30})
        self.assertEqual(rows,[(2,30,163)])


class Device(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.device = self.root / PCI
        self.device.mkdir()
        self.ids = self.root / "amdgpu.ids"
        self.ids.write_text("747E, C8, AMD Radeon Test")
        card = self.root / "card1"
        card.mkdir()
        (card / "device").symlink_to(self.device)
        (self.device / "driver").symlink_to(self.root / "amdgpu")
        for key, value in {
            "device": "0x747e", "revision": "0xc8", "gpu_busy_percent": "48",
            "mem_info_vram_used": "1024", "mem_info_vram_total": "4096",
            "hwmon/hwmon2/temp1_label": "edge", "hwmon/hwmon2/temp1_input": "52000",
            "hwmon/hwmon2/power1_average": "26000000", "hwmon/hwmon2/freq1_input": "1800000000",
            "ip_discovery/die/0/UVD/0/major": "4", "vcn_busy_percent": "21",
        }.items():
            path = self.device / key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(value)

    def test_discovery_and_sensors(self):
        backend = amdgpu.probe(self.root, self.ids)
        self.assertEqual(backend.pci, PCI)
        gpu = GPUManager(backend)
        with patch.object(amdgpu, "find_handles") as scan:
            gpu.tick()
            summary = gpu.summary()
            extended = gpu.summary(sensors=True)
            self.assertEqual(extended["coreMHz"], 1800)
            self.assertIsNone(extended["fan"])
            scan.assert_not_called()
        self.assertEqual(summary["name"], "Radeon Test")
        self.assertEqual(summary["temp"], 52)
        self.assertEqual(summary["watts"], 26)
        self.assertEqual(summary["history"], [[48, 25]])
        detail = gpu.snapshot(str)
        self.assertEqual(detail["coreMHz"], 1800)
        self.assertIsNone(detail["fan"])
        self.assertIn(("video", 21), detail["engines"])
        (self.device / "gpu_busy_percent").unlink()
        gpu.tick()
        self.assertTrue(gpu.snapshot(str)["unavailable"])
        self.assertIsNone(amdgpu.probe(self.root, self.ids))

    def test_reused_card_number_never_substitutes_another_device(self):
        link = self.root/"card1/device"
        replacement = self.root/"0000:09:00.0"
        replacement.mkdir()
        (replacement/"driver").symlink_to(self.root/"amdgpu")
        (replacement/"gpu_busy_percent").write_text("91")
        pool = amdgpu.probe(self.root, self.ids)
        gpu = GPUManager(pool)
        for sample_gap in (False, True):
            gpu.tick()
            self.assertEqual(gpu.summary()["history"], [[48, 25]])
            link.unlink()
            if sample_gap:
                gpu.tick()
            link.symlink_to(replacement)
            gpu.tick()
            self.assertTrue(gpu.snapshot(str)["unavailable"])
            self.assertFalse(gpu.history)
            link.unlink()
            link.symlink_to(self.device)
        (self.device/"driver").unlink()
        (self.device/"driver").symlink_to(self.root/"other")
        gpu.tick()
        self.assertFalse(gpu.summary())

    def test_no_local_heap(self):
        (self.device/"mem_info_vram_total").write_text("0")
        (self.device/"mem_info_gtt_used").write_text("8192")
        source = GPUManager(amdgpu.detect(self.root, self.ids).cards[0])
        source.tick()
        data = source.summary()
        self.assertEqual(data["history"], [[48]])
        self.assertTrue(data["shared"])
        self.assertIsNone(data["total"])
        self.assertEqual(data["used"], 8192)

    def test_other_driver(self):
        (self.device / "driver").unlink()
        (self.device / "driver").symlink_to(self.root / "other")
        self.assertIsNone(amdgpu.probe(self.root, self.ids))

    def test_idle_scan_new_client_and_exit(self):
        backend = amdgpu.probe(self.root, self.ids)
        with (patch.object(amdgpu, "find_handles", return_value=[]) as scan,
              patch.object(amdgpu, "collect_clients", return_value={}) as clients,
              patch.object(amdgpu.time, "monotonic_ns") as clock):
            for i in range(61):
                clock.return_value = (i+1)*10**9
                details = backend.details(str)
                self.assertTrue(details.ready)
                self.assertEqual(details.rows, [])
                self.assertIsNone(dict(details.engines)["gfx"])
            self.assertGreater(scan.call_count, 1)
            for ns, ready in ((0, False), (100000000, True), (None, True)):
                clock.return_value += 10**9
                clients.return_value = {} if ns is None else {"x": (2, 12, {"gfx": ns})}
                details = backend.details(str)
                self.assertEqual(details.ready, ready)
                self.assertEqual(details.rows, [] if ns is None else [("2", 2, 10 if ns else None, 12)])

    def test_idle_process_with_partly_unknown_residency_remains_visible(self):
        backend = amdgpu.probe(self.root, self.ids)
        with (patch.object(amdgpu, "find_handles", return_value=[]),
              patch.object(amdgpu, "collect_clients") as clients,
              patch.object(amdgpu.time, "monotonic_ns") as clock):
            for i, (ns, expected) in enumerate(((0, None), (0, 0), (200, 20), (200, 0))):
                clock.return_value = (i+1)*10**9
                clients.return_value = {"a": (22, None, {"gfx": ns*10**6}),
                                        "b": (22, 256*1024**2, {"gfx": 0})}
                self.assertEqual(backend.details(str).rows, [("22", 22, expected, None)])

    def test_new_process_has_no_rate_until_two_samples(self):
        backend = amdgpu.probe(self.root, self.ids)
        with (patch.object(amdgpu, "find_handles", return_value=[]),
              patch.object(amdgpu, "collect_clients") as clients,
              patch.object(amdgpu.time, "monotonic_ns") as clock):
            for i, (busy, expected) in enumerate(((None, None), (750, None), (750, 0), (1500, 75))):
                clock.return_value = (i+1)*10**9
                clients.return_value = {"steady": (1, 100, {"gfx": 0})}
                if busy is not None:
                    clients.return_value["new"] = (2, 16*1024**2, {"gfx": busy*10**6})
                details = backend.details(str)
                if i:
                    self.assertTrue(details.ready)
                    self.assertIn(("2", 2, expected, 16*1024**2), details.rows)

    def test_details_cache_and_sampling_gap(self):
        backend = amdgpu.probe(self.root, self.ids)
        with (patch.object(amdgpu, "find_handles", return_value=[(3, "5")]) as scan,
              patch.object(amdgpu, "collect_clients") as clients,
              patch.object(amdgpu.time, "monotonic_ns") as clock):
            clock.return_value = 10**9
            clients.return_value = {"x": (3, 800, {"gfx": 10})}
            self.assertFalse(backend.details(str).ready)
            backend.details(str)
            clients.assert_called_once()
            clock.return_value += 10**9
            clients.return_value = {"x": (3, 900, {"gfx": 400000010})}
            self.assertEqual(backend.details(str).rows, [("3", 3, 40, 900)])
            scan.assert_called_once()
            clock.return_value += 5 * 10**9
            backend.sample()
            self.assertFalse(backend.details(str).ready)
            self.assertEqual(scan.call_count, 2)

    def test_malformed_client(self):
        self.assertIsNone(parse_client(SAMPLE.replace("1234 KiB", "invalid"), PCI))
