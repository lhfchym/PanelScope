# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stderr, redirect_stdout

from backend import __version__, diagnostics


class SupportReport(unittest.TestCase):
    def test_output_has_only_expected_fields(self):
        sensitive = "private-name /home/test/notes 192.0.2.41 gpu=0000:99:00.1"
        status = dict(required={"qt":False}, service=False, network="missing", gpu=False, drivers={"amdgpu":"gpu-absent"})
        with (patch.object(diagnostics, "inspect", return_value=status),
              patch.object(diagnostics, "run", return_value="Permission denied "+sensitive+"\nImportError "+sensitive),
              patch.object(diagnostics, "qtpaths", return_value="6.10.3-"+sensitive) as qtpaths,
              patch("platform.release", return_value="6.11-"+sensitive),
              patch.dict(os.environ, XDG_SESSION_TYPE=sensitive, KDE_SESSION_VERSION=sensitive)):
            data = diagnostics.generate()
        qtpaths.assert_called_once_with("--qt-version")
        self.assertEqual(data["version"], __version__)
        self.assertEqual(data["recent_service_log"]["matches"], {"permission": 1, "dependency": 1})
        self.assertEqual(data["environment"]["qt"], "6.10")
        self.assertEqual(data["environment"]["session"], "unknown")
        self.assertEqual(data["missing"], ["qt"])
        for word in sensitive.split():
            self.assertNotIn(word, str(data))
        self.assertFalse(diagnostics.summarize(None)["available"])

    def test_private_new_file_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"report.json"
            with (patch("sys.argv", ["diagnose", "--output", str(dest)]),
                  redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()),
                  patch.object(diagnostics, "formatted", return_value="{}")):
                diagnostics.main()
                self.assertEqual(dest.stat().st_mode & 0o777, 0o600)
                dest.write_text("original")
                with self.assertRaises(SystemExit):
                    diagnostics.main()
                self.assertEqual(dest.read_text(), "original")
