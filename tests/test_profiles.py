# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import errno
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from backend.profiles import OPTIONS, defaults, transfer


class Profiles(unittest.TestCase):
    def test_filesystems_without_hard_links_still_never_replace(self):
        path = self.folder/"external.panelscope.json"
        args = ("export", "gpu", path.as_uri(), json.dumps(defaults("gpu")))
        with patch("backend.output.os.link", side_effect=OSError(errno.EOPNOTSUPP, "no links")):
            self.assertEqual(transfer(*args), {"saved": True})
            self.assertEqual(transfer("import", "gpu", path.as_uri(), "")["settings"], defaults("gpu"))
            path.write_text("preserved")
            self.assertEqual(transfer(*args), {"error": "exists"})
            self.assertEqual(path.read_text(), "preserved")
        self.assertEqual(list(self.folder.iterdir()), [path])

    def test_failed_publication_leaves_no_partial_file(self):
        # A file size limit exercises buffered write/close errors. Confine
        # the resource limit to a disposable interpreter.
        subprocess.run([sys.executable, "-B", "-c", """
import json, resource, sys
from pathlib import Path
from backend.profiles import defaults, transfer
from backend.output import write_report
folder = Path(sys.argv[1])
path = folder/"gpu.panelscope.json"
args = ("export", "gpu", path.as_uri(), json.dumps(defaults("gpu")))
limits = resource.getrlimit(resource.RLIMIT_FSIZE)
resource.setrlimit(resource.RLIMIT_FSIZE, (64, limits[1]))
assert transfer(*args) == {"error": "io"}
try:
    write_report(folder/"report.json", "gpu", b"x"*500)
except OSError:
    pass
else:
    raise AssertionError("Report write should have failed")
resource.setrlimit(resource.RLIMIT_FSIZE, limits)
assert not list(folder.iterdir())
assert transfer(*args) == {"saved": True}
assert transfer("import", "gpu", path.as_uri(), "")["settings"] == defaults("gpu")
""", str(self.folder)], check=True)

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
