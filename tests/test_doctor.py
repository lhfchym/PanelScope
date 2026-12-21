# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from contextlib import redirect_stderr, redirect_stdout
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import __version__, doctor


class Preflight(unittest.TestCase):
    def test_optional_failures_and_missing_dependencies(self):
        data = dict(required={"qt":True}, network="missing", gpu=False, service=False)
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(doctor.report(data), 0)
            self.assertIn("PanelScope " + __version__, output.getvalue())
            data["required"]["qt"] = False
            self.assertEqual(doctor.report(data), 1)
        self.assertIn("qt", errors.getvalue())

    @patch("backend.doctor.qml_roots", return_value=[])
    @patch("backend.doctor.run", return_value=None)
    def test_no_qml_or_systemd(self, *_):
        data = doctor.inspect()
        self.assertFalse(data["required"]["systemd --user"])
        self.assertFalse(any(data["required"][key] for key in doctor.QML))

    def test_helper_inspection_does_not_run_program(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"helper"
            self.assertEqual(doctor.helper_status(path), "missing")
            path.touch()
            self.assertEqual(doctor.helper_status(path), "permission")
            path.chmod(0o700)
            with patch("os.getxattr", side_effect=OSError):
                self.assertEqual(doctor.helper_status(path), "unverified")
            with patch("os.getxattr", return_value=bytes(4)+bytes([0,32,0,0])):
                self.assertEqual(doctor.helper_status(path), "cap_net_raw")
