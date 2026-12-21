# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import json
import os
import dbus
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, Mock, patch

from backend import __version__
from tools.desktop import NAMESPACES, parse_args, sandbox
from tools.desktop_session import Session, prepare_wallpaper, verify_isolation


class Isolation(unittest.TestCase):
    def test_wallpaper_uses_project_version(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, XDG_DATA_HOME=tmp):
            prepare_wallpaper({"mock_gpu": None})
            path = Path(tmp)/"plasma/wallpapers/org.panelscope.test/metadata.json"
            plugin = json.loads(path.read_text())["KPlugin"]
            self.assertEqual(plugin["Version"], __version__)
            self.assertEqual(plugin["License"], "GPL-3.0-or-later")

    def test_status_failure_preserves_control_loop(self):
        for error in (dbus.DBusException("timeout"), ValueError("bad JSON"), TimeoutError()):
            session = Mock()
            session.launch.return_value = {"generation": 1}
            session.status.side_effect = [error, {"generation": 1}]
            session.wm.poll.return_value = None
            session.shell.poll.return_value = session.collector.poll.return_value = None
            clients = [MagicMock() for _ in range(3)]
            for client, action in zip(clients, (b"status", b"status", b"stop")):
                client.recv.return_value = action
            with patch("tools.desktop_session.socket.socket") as sock, patch("builtins.print"):
                listener = sock.return_value.__enter__.return_value
                listener.accept.side_effect = [(client, None) for client in clients]
                Session.run(session, False)
            replies = [json.loads(c.sendall.call_args.args[0]) for c in clients]
            self.assertIn("error", replies[0])
            self.assertEqual(replies[1:], [{"generation": 1}, {"stopped": True}])
            session.launch.assert_called_once()
            session.close_apps.assert_called_once()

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
