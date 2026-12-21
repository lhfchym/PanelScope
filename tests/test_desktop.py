import os
from pathlib import Path
import unittest
from unittest.mock import patch

from tools.desktop import NAMESPACES, parse_args, sandbox
from tools.desktop_session import verify_isolation


class Isolation(unittest.TestCase):
    def test_current_pid_namespace_rejected(self):
        host = {key: os.readlink("/proc/self/ns/" + key) for key in NAMESPACES}
        with self.assertRaisesRegex(RuntimeError, "private pid"):
            verify_isolation(host)

    def test_missing_bwrap_refuses_to_start(self):
        with patch("tools.desktop.os.getuid", return_value=1000), patch(
                "tools.desktop.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Missing dependency: bwrap"):
                sandbox(parse_args(["desktop", "--headless"]), Path("/lab"))

    def test_mock_no_display_or_sysfs(self):
        with patch("tools.desktop.os.getuid", return_value=1000), patch(
                "tools.desktop.shutil.which", return_value="/usr/bin/tool"):
            command = sandbox(parse_args(["desktop", "--mock", "--headless"]), Path("/lab"))
        self.assertEqual(command[0], "/usr/bin/bwrap")
        for flag in ("--unshare-all", "--die-with-parent", "--clearenv", "--new-session", "--proc"):
            self.assertIn(flag, command)
        self.assertNotIn("/run/parent-wayland", command)
        self.assertNotIn("/sys/devices", command)
        self.assertNotIn("--share-net", command)
        self.assertNotIn("/run/user", command)
