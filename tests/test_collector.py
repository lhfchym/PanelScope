import json
import unittest
from unittest.mock import patch

from backend.collector import Collector


class Snapshots(unittest.TestCase):
    def test_compact_and_on_demand_modes(self):
        with patch("backend.collector.Network") as network:
            source = Collector()
            source.network.rates = [123, 456]
            source.network.snapshot.return_value = {"rows": []}
            with patch.object(source.system.processes, "sample", return_value=[]) as processes:
                source.tick()
                source.tick()
                compact = source.snapshot("compact")
                self.assertEqual(set(compact), {"cpu", "ram", "down", "up"})
                self.assertEqual(compact["up"], 456)
                network.return_value.snapshot.assert_not_called()
                processes.assert_not_called()
                for mode in ("cpu", "ram", "net"):
                    data = json.loads(json.dumps(source.snapshot(mode)))
                    self.assertEqual(len(data["history"]), 2)
                    expected = [123, 456] if mode == "net" else [compact[mode]]
                    self.assertEqual(data["history"][-1], expected)
                self.assertEqual(source.snapshot("unknown"), {})
                source.close()
                source.network.close.assert_called_once()
