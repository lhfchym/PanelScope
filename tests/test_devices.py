# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from unittest.mock import Mock
import unittest
from backend.gpu_backends import GPUDevices
from backend.gpu_backends.api import Backend, Discovery, Sample


class Inventory(unittest.TestCase):
    def test_mixed_devices_and_failure_isolation(self):
        cards = [Mock(spec=Backend, pci="0000:0%d:00.0" % i, driver="test") for i in range(2)]
        for i, card in enumerate(cards):
            card.sample.return_value = Sample(str(i), 30+i)
        cleanup = Mock()
        pool = GPUDevices.discover([("a", lambda: Discovery([cards[0]])),
                                    ("b", Mock(side_effect=PermissionError)),
                                    ("c", lambda: Discovery(cards, release=cleanup))])
        pool.tick()
        self.assertEqual(len(pool.cards), 2)
        self.assertEqual(pool.snapshot("gpuSummary", str)["usage"], 30)
        self.assertEqual(pool.snapshot("gpuSummary:"+cards[1].pci, str)["usage"], 31)
        cards[1].sample.return_value = Sample("B", None, used=24, shared=True)
        pool.tick()
        other = pool.snapshot("gpuSummary:"+cards[1].pci, str)
        self.assertEqual(other["history"], [])
        self.assertEqual(other["used"], 24)
        self.assertEqual(pool.snapshot("gpuSummary", str)["history"], [[30], [30]])
        pool.close()
        pool.close()
        cleanup.assert_called_once()
