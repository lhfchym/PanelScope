from datetime import datetime
from pathlib import Path
import tempfile
import unittest

from backend.network import Traffic, delta, interfaces
from backend.system import usage, mem_info


class Counters(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name)/"counters"
        self.c = Traffic(self.file)

    def sample(self, date, pair):
        return self.c.update({"eth0":pair},datetime.fromisoformat(date),1)

    def test_restart(self):
        self.sample("2026-12-19",[5000,100])
        self.assertEqual(self.c.state["today"],[0,0])
        self.sample("2026-12-19",[5200,102])
        self.c.save()
        self.c = Traffic(self.file)
        self.assertEqual(self.sample("2026-12-19",[5300,104])["eth0"],[0,0])
        self.assertEqual(self.c.state["today"],[300,4])
        self.c.boot="another boot"
        self.sample("2026-12-19",[600,200])
        self.assertEqual(self.c.state["today"],[300,4])

    def test_rollover(self):
        self.sample("2026-12-30",[5000,100])
        self.sample("2026-12-30",[5200,120])
        self.sample("2026-12-31",[5300,140])
        self.assertEqual(self.c.state["today"],[100,20])
        self.assertEqual(self.c.state["month"],[300,40])
        self.sample("2027-01-01",[5400,150])
        self.assertEqual(self.c.state["today"],[100,10])
        self.assertEqual(self.c.state["month"],[100,10])

    def test_rates(self):
        self.assertEqual(delta([100,300],[800,200]),[100,100])
        self.assertEqual(usage((500,300),(400,210)),10)
        self.assertEqual(usage((500,300),(500,300)),0)
        self.assertLessEqual(mem_info()["percent"],100)
        self.assertNotIn("lo",interfaces())

if __name__ == "__main__":
    unittest.main()
