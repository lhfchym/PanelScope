from pathlib import Path
import unittest
from unittest.mock import patch
from backend.gpu import GPU,calculate,collect_clients,parse_client

PCI="0000:08:00.0"
SAMPLE=f"""drm-driver: amdgpu
drm-pdev: {PCI}
drm-client-id: 11
drm-resident-vram: 1234 KiB
drm-memory-vram: 4567 KiB
drm-engine-gfx: 50000000 ns
drm-engine-compute: 22000000 ns
drm-engine-enc: 201000000 ns
"""


class Clients(unittest.TestCase):
    def test_summary_window(self):
        with patch.object(GPU,"discover"):
            gpu=GPU()
        self.assertEqual(gpu.summary(),{})
        gpu.temps={}
        gpu.hw=Path("/sys/nonexistent")
        gpu.name="test"
        gpu.busy,gpu.used,gpu.total=59,4,16
        gpu.history.extend([[i,25] for i in range(60)])
        with patch("backend.gpu.number",return_value=17), patch("backend.gpu.find_handles") as scan:
            summary=gpu.summary()
            scan.assert_not_called()
        self.assertEqual(summary["history"],[[i,25] for i in range(35,60)])
        self.assertEqual(summary["watts"],17)
        self.assertEqual(len(gpu.history),60)

    def test_parse(self):
        self.assertEqual(parse_client(SAMPLE,PCI),("11",1234*1024,
            {"gfx":50000000,"compute":22000000,"enc":201000000}))
        self.assertIsNone(parse_client(SAMPLE,"0000:09:00.0"))
        self.assertIsNone(parse_client("pos: 0",PCI))

    def test_fd_aliases(self):
        with patch("backend.gpu.text",return_value=SAMPLE):
            snap=collect_clients(PCI,[(55,"1"),(55,"2"),(56,"4")])
        self.assertEqual(len(snap),1)
        self.assertEqual(snap["11"][0],55)

    def test_unified(self):
        cid,vram,engines=parse_client(SAMPLE,PCI)
        snap={cid:(22,vram,engines)}
        rows,totals=calculate(snap,{cid:(22,0,{"gfx":10000000,"enc":1000000})},10**9,True)
        self.assertEqual(totals,{"gfx":4,"compute":2.2,"video":20})
        self.assertEqual(rows,[(22,20,vram)])
        self.assertEqual(calculate(snap,{},10**9,True)[0],[(22,0,vram)])

    def test_counter_reset_and_parallel_engines(self):
        prev={"a":(2,0,{"gfx":90000000}),"b":(2,0,{})}
        now={"a":(2,123,{"gfx":100,"dec":200000000}),"b":(2,40,{"enc":300000000})}
        rows,eng=calculate(now,prev,10**9,False)
        self.assertEqual(eng,{"gfx":0,"dec":20,"enc":30})
        self.assertEqual(rows,[(2,30,163)])
