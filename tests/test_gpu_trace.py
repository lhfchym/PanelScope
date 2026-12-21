# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from contextlib import redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from backend.gpu_backends import GPUDevices, GPUManager
from backend.gpu_backends.api import Details, Sample
from tools import gpu_trace as trace
from tools.preview import arguments


class TestCard:
    driver = "xe"

    def sample(self):
        return Sample("private model", 42, 4000, shared=True, estimated=True)

    def details(self, process_name):
        return Details(rows=[("private name", 987654, None, 4000), (process_name(999888), 999888, 42, None)],
                       engines=[("gfx", 42), ("enhance", None), ("sensitive", 40)], ready=True, core_mhz=930)


def fixture():
    pool = GPUDevices({"0000:0a:00.0": GPUManager(TestCard())})
    with patch.object(trace.time, "sleep"), patch.object(trace, "process_name", return_value="other"):
        return trace.record(pool, 2)


class Recording(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"sample.json"
        self.data = fixture()

    def test_private_local_file_and_pseudonyms(self):
        path = trace.save(self.data, self.path)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(trace.load(path), self.data)
        with self.assertRaises(FileExistsError):
            trace.save(self.data, path)
        raw = path.read_text()
        for secret in ("private", "987654", "999888", "0000:0a:", "sensitive", "history", "name"):
            self.assertNotIn(secret, raw)
        frames = self.data["cards"][0]["frames"]
        self.assertEqual(frames[0]["rows"], [[1, 42, None, 1], [2, None, 4000, 2]])
        self.assertEqual(frames[0], frames[1])

    def test_group_ids_round_trip_without_exposing_names(self):
        class Apps(TestCard):
            def details(self, resolve):
                return Details(rows=[(resolve(pid), pid, busy, 4000)
                                     for pid, busy in [(90001, 30), (90002, 30), (90003, 50)]], ready=True)

        pool = GPUDevices({"gpu": GPUManager(Apps())})
        with (patch.object(trace.time, "sleep"),
              patch.object(trace, "process_name", side_effect=lambda pid: "otherapp" if pid == 90003 else "workers")):
            data = trace.record(pool, 2)
        trace.save(data, self.path)
        raw = self.path.read_text()
        for secret in ("workers", "otherapp", "90001", "90002", "90003"):
            self.assertNotIn(secret, raw)
        source = trace.Replay(trace.load(self.path), 0)
        rows = source.snapshot("gpu")["rows"]
        self.assertEqual(rows[1][0], rows[2][0])
        self.assertNotEqual(rows[0][0], rows[1][0])
        self.assertEqual(len({r[1] for r in rows}), 3)
        source.tick()
        self.assertEqual(source.snapshot("gpu")["rows"], rows)

    def test_legacy_client_labels(self):
        self.data["version"] = 1
        for frame in self.data["cards"][0]["frames"]:
            frame["rows"] = [r[:3] for r in frame["rows"]]
        trace.save(self.data, self.path)
        replay = trace.Replay(trace.load(self.path), 0)
        self.assertEqual(replay.snapshot("gpu")["rows"][1], ("Client 2", 2, None, 4000))

    def test_replay_and_offline_gap(self):
        self.data["cards"][0]["frames"].append(None)
        source = trace.Replay(self.data, 0)
        source.tick()
        self.assertEqual(source.snapshot("gpuSummarySensors")["coreMHz"], 930)
        details = source.snapshot("gpu")
        self.assertEqual(details["engines"], [("gfx", 42), ("enhance", None)])
        self.assertEqual(details["rows"][1], ("Client 2", 2, None, 4000))
        self.assertTrue(details["shared"] and details["estimated"])
        self.assertEqual(details["history"], [[42]])
        source.tick()
        source.tick()
        self.assertTrue(source.snapshot("gpu")["unavailable"])
        source.tick()
        self.assertEqual(source.snapshot("gpu")["history"], [[42]])

    def test_multicard_and_preview_arguments(self):
        second = deepcopy(self.data["cards"][0])
        second["driver"] = "nvidia"
        second["frames"][0].update(usage=0, estimated=False, shared=False, total=8000)
        self.data["cards"].append(second)
        trace.save(self.data, self.path)
        args = arguments(["gpu", "--replay", str(self.path), "--device", "1"])
        source = trace.Replay(args.replay, args.device)
        source.tick()
        self.assertEqual(source.snapshot("gpu")["driver"], "nvidia")
        self.assertEqual(source.snapshot("gpu")["history"][-1], [0, 50])
        self.assertEqual(source.snapshot("gpuSummary:0")["driver"], "xe")
        for flags in (["--device", "2"], ["--device", "-1"], ["--mock"], ["cpu"], ["--scenario", "dual"]):
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                arguments(["--replay", str(self.path), *flags])

    def test_detail_error_code_is_preserved_but_text_is_rejected(self):
        frame = self.data["cards"][0]["frames"][0]
        frame.update(issue="gpu-details", rows=[], ready=False)
        replay = trace.Replay(trace.validate(self.data), 0)
        replay.tick()
        self.assertEqual(replay.snapshot("gpu")["issue"], "gpu-details")
        frame["issue"] = "private"
        with self.assertRaises(ValueError):
            trace.validate(self.data)

    def test_untrusted_recordings(self):
        for change in (dict(usage=-1), dict(usage=True), dict(watts=float("nan")),
                       dict(temp=float("inf")), dict(name="private"), dict(rows=[["name", 1, 5]]),
                       dict(rows=[[1, 41, None, 1]]*65), dict(rows=[[1, 41, None, "private"]]), dict(engines={"<img>": 9}), dict(shared=1)):
            bad = deepcopy(self.data)
            bad["cards"][0]["frames"][0].update(change)
            with self.assertRaises(ValueError):
                trace.validate(bad)
        for bad in (None, {}, dict(self.data, version=3), dict(self.data, cards=[]),
                    dict(self.data, cards=[dict(driver="unknown", frames=[None])])):
            self.path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                trace.load(self.path)
        self.path.write_bytes(b" "*(trace.MAX_BYTES+1))
        with self.assertRaises(ValueError):
            trace.load(self.path)
        with self.assertRaises(ValueError):
            trace.record(GPUDevices({}), 1)
