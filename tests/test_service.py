# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest
import dbus
from gi.repository import GLib
from unittest.mock import Mock, patch

from backend.service import Monitor


class Polling(unittest.TestCase):
    def setUp(self):
        self.source = Mock()
        self.source.snapshot.side_effect = lambda mode: dict(mode=mode)
        with patch("dbus.service.Object.__init__", return_value=None):
            self.monitor = Monitor(None, self.source)

    def test_share_and_refresh(self):
        m = self.monitor
        m.tick()
        self.assertEqual(m.Snapshot("compact"), m.Snapshot("compact"))
        m.tick()  # no half-second sampling requested
        m.Snapshot("compact")
        self.source.snapshot.assert_called_once_with("compact")
        m.tick()
        m.Snapshot("compact")
        m.Snapshot("gpuSummary")
        self.assertEqual(self.source.snapshot.call_count, 3)
        m.Snapshot("fast:compact")
        m.tick()
        self.source.subtick.assert_called_once()
        m.Snapshot("compact")
        self.assertEqual(self.source.snapshot.call_count, 4)

    def test_bounded_cache(self):
        for n in range(40):
            self.monitor.Snapshot("net:if:"+str(n))
        self.assertEqual(len(self.monitor.replies), 24)
        self.monitor.tick()
        self.assertFalse(self.monitor.replies)

    def test_glib_recovers_from_a_bad_sample(self):
        m = self.monitor
        m.tick()
        m.Snapshot("compact")
        loop = GLib.MainLoop()
        def sample():
            if not m.failures:
                raise OSError("bad frame")
            loop.quit()
        self.source.tick.side_effect = sample
        timer = GLib.timeout_add(5, m.tick)
        deadline = GLib.timeout_add(1500, loop.quit)
        try:
            with self.assertLogs(level="ERROR"):
                loop.run()
            self.assertEqual(self.source.tick.call_count, 3)
            self.assertEqual(m.failures, 0)
            m.Snapshot("compact")
            self.assertEqual(self.source.snapshot.call_count, 2)
        finally:
            for tag in (timer, deadline):
                if loop.get_context().find_source_by_id(tag):
                    GLib.source_remove(tag)

    def test_fast_failure_hides_stale_frame_and_repeated_failures_stop(self):
        m = self.monitor
        m.stop = Mock()
        m.tick()
        m.Snapshot("fast:compact")
        self.source.subtick.side_effect = ValueError()
        self.source.tick.side_effect = KeyError()
        with self.assertLogs(level="ERROR"):
            self.assertTrue(m.tick())
            with self.assertRaises(dbus.DBusException):
                m.Snapshot("compact")
            self.assertTrue(m.tick())
            self.assertFalse(m.tick())
        m.stop.assert_called_once()
