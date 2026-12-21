# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest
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
