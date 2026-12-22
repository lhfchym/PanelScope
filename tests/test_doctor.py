# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from contextlib import redirect_stderr, redirect_stdout
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import __version__, doctor


class Preflight(unittest.TestCase):
    def test_translation_context_requires_the_actual_export_in_the_first_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp)/"old", Path(tmp)/"backport"
            for root, name in ((old, "KI18n"), (new, "KLocalizedQmlContext")):
                module = root/"org/kde/ki18n"
                module.mkdir(parents=True)
                (module/"qmldir").write_text("module org.kde.ki18n\ntypeinfo types.qmltypes\n")
                (module/"types.qmltypes").write_text(
                    'name: "KLocalizedQmlContext"\nexports: [\n"org.kde.ki18n/' + name + ' 1.0"]')
            self.assertFalse(doctor.translation_context([old, new]))
            self.assertTrue(doctor.translation_context([new, old]))
            with patch.dict(os.environ, QML2_IMPORT_PATH=str(old), QML_IMPORT_PATH=str(new)):
                self.assertFalse(doctor.translation_context(doctor.qml_roots()))
            info = new/"org/kde/ki18n/types.qmltypes"
            export = info.read_text()
            for flag in ("isSingleton: true", "isCreatable: false"):
                info.write_text("Component {\n" + export + "\n" + flag + "\n}")
                self.assertFalse(doctor.translation_context([new]))
            info.write_text("Component { isSingleton: true }\nComponent {\n" + export + "\n}")
            self.assertTrue(doctor.translation_context([new]))
            (new/"org/kde/ki18n/types.qmltypes").unlink()
            self.assertFalse(doctor.translation_context([new]))

    def test_qtpaths_prefers_versioned_tool_on_path(self):
        with (patch("shutil.which", return_value="/opt/qt/bin/qtpaths6") as which,
              patch.object(doctor, "run", return_value="6.10.1") as run):
            self.assertEqual(doctor.qtpaths("--qt-version"), "6.10.1")
        which.assert_called_once_with("qtpaths6")
        run.assert_called_once_with("/opt/qt/bin/qtpaths6", "--qt-version")

    def test_qtpaths_finds_arch_tools_for_version_and_qml(self):
        def lookup(name, path=None):
            if path and "/usr/lib/qt6/bin" in path.split(":") and name == "qtpaths6":
                return "/usr/lib/qt6/bin/qtpaths6"

        with (patch("shutil.which", side_effect=lookup),
              patch.object(doctor, "run", side_effect=["6.12.1", "/opt/custom/qml"]) as run):
            self.assertEqual(doctor.qtpaths("--qt-version"), "6.12.1")
            self.assertIn(Path("/opt/custom/qml"), doctor.qml_roots())
        run.assert_any_call("/usr/lib/qt6/bin/qtpaths6", "--qt-version")
        run.assert_any_call("/usr/lib/qt6/bin/qtpaths6", "--query", "QT_INSTALL_QML")

    def test_qtpaths_absent_skips_generic_tool_on_path(self):
        def lookup(name, path=None):
            if name == "qtpaths" and path is None:
                return "/usr/bin/qtpaths"

        with patch("shutil.which", side_effect=lookup), patch.object(doctor, "run") as run:
            self.assertIsNone(doctor.qtpaths("--qt-version"))
            self.assertIn(Path("/usr/lib/qt6/qml"), doctor.qml_roots())
        run.assert_not_called()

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
