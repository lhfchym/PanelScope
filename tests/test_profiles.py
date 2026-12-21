# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.profiles import OPTIONS, defaults, transfer


class Profiles(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_round_trip(self):
        for name in OPTIONS:
            values = defaults(name)
            values["rankChoice"] = 2
            path = self.folder / (name+" 导出.panelscope.json")
            payload = json.dumps(values)
            self.assertTrue(transfer("export", name, path.as_uri(), payload)["saved"])
            self.assertEqual(transfer("import", name, path.as_uri(), "")["settings"], values)
            self.assertEqual(transfer("export", name, path.as_uri(), payload)["error"], "exists")
            other = "gpu" if name != "gpu" else "memory"
            self.assertEqual(transfer("import", other, path.as_uri(), "")["error"], "widget")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_invalid_data(self):
        path = self.folder/"bad.panelscope.json"
        valid = defaults("gpu")
        for patch in [dict(coreWarningLevel=95), dict(vramCriticalLevel=101), dict(readoutLayout=-1),
                      dict(primaryReading=2), dict(rankChoice=True), dict(coreAlerts="true"),
                      dict(gpuDevice="../bad"), dict(vramColor="red"), dict(unknown=True)]:
            self.assertEqual(transfer("export", "gpu", path.as_uri(), json.dumps(valid|patch)),
                             {"error":"invalid"})
            self.assertFalse(path.exists())
        for data in ["[]", "{}", "x"*18000, '{"version": 2}', '"bad"', json.dumps(dict(
                format="PanelScope", version=1, widget="gpu", settings=valid|{"coreAlerts":1}))]:
            path.write_text(data)
            self.assertEqual(transfer("import", "gpu", path.as_uri(), ""), {"error":"invalid"})

    def test_paths(self):
        for url in ("https://host/x.panelscope.json", "file://host/x.panelscope.json",
                    "file:../x.panelscope.json", (self.folder/"file.txt").as_uri()):
            self.assertEqual(transfer("export", "gpu", url, "{}"), {"error":"path"})
        path = self.folder/"link.panelscope.json"
        path.symlink_to(self.folder/"actual")
        self.assertEqual(transfer("import", "cpu", path.as_uri(), ""), {"error":"io"})
