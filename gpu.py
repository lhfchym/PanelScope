"""Read AMDGPU sysfs metrics and per-client DRM accounting without extra privileges."""
from collections import defaultdict, deque
import os
from pathlib import Path
import time


def text(path):
    try:
        with open(path, errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


def number(path, divisor=1):
    raw = text(path)
    if not raw.isdecimal():
        return None
    return round(int(raw)/divisor)


def model_name(device):
    did = text(device/"device").removeprefix("0x").upper()
    rev = text(device/"revision").removeprefix("0x").upper()
    for line in text("/usr/share/libdrm/amdgpu.ids").splitlines():
        parts = [s.strip() for s in line.split(",",2)]
        if parts[:2] == [did,rev] and len(parts)==3:
            return parts[2].removeprefix("AMD ")
    return "AMD Radeon"


def parse_client(raw, pci):
    values = {}
    for line in raw.splitlines():
        key, _, val = line.partition(":")
        if key.startswith("drm-"):
            values[key[4:]] = val.strip()
    if values.get("driver")!="amdgpu" or values.get("pdev")!=pci or not values.get("client-id"):
        return None
    resident = values.get("resident-vram",values.get("memory-vram","0")).split()
    vram = int(resident[0])*{"KiB":1024,"MiB":1048576}.get(resident[-1],1)
    counters = {k[7:]:int(v.split()[0]) for k,v in values.items()
                if k.startswith("engine-") and v.endswith(" ns")}
    return values["client-id"],vram,counters


def find_handles(devices):
    handles = []
    for pid in sorted(int(p) for p in os.listdir("/proc") if p.isdecimal()):
        folder = f"/proc/{pid}/fd"
        try:
            descriptors = os.listdir(folder)
        except OSError:
            continue
        for fd in descriptors:
            try:
                if os.readlink(folder+"/"+fd) in devices:
                    handles.append((pid,fd))
            except OSError:
                continue
    return handles


def collect_clients(pci, handles):
    # Duplicate FDs and inherited descriptors can refer to the same DRM client.
    clients = {}
    for pid,fd in handles:
        try:
            item = parse_client(text(f"/proc/{pid}/fdinfo/{fd}"),pci)
        except (ValueError,IndexError):
            continue
        if item:
            cid,vram,counters = item
            clients.setdefault(cid,(pid,vram,counters))
    return clients


def calculate(current, previous, elapsed_ns, unified):
    by_pid = defaultdict(lambda: [0,defaultdict(int)])
    total = defaultdict(int)
    # VCN 4 exposes the same 'enc' queue for hardware decode AND encode.
    for cid,(pid,vram,counters) in current.items():
        proc = by_pid[pid]
        proc[0] += vram
        if cid not in previous or elapsed_ns<=0:
            continue
        before = previous[cid][2]
        for key,value in counters.items():
            engine = "video" if unified and key in ("enc","dec","vcn") else key
            change = max(0,value-before.get(key,0))
            proc[1][engine] += change
            total[engine] += change
    def percent(t):
        return round(min(100,100*t/max(elapsed_ns,1)),2)
    # Independent engines may run concurrently. Use the busiest per PID for ranking.
    rows = [(pid,percent(max(times.values(),default=0)),vram) for pid,(vram,times) in by_pid.items()]
    return rows,{k:percent(v) for k,v in total.items()}


class GPU:
    def __init__(self):
        self.history = deque(maxlen=60)
        self.past = {}
        self.last = 0
        self.scan_time = 0
        self.handles = []
        self.device = None
        self.result = {}
        self.discover()

    def discover(self):
        for card in sorted(Path("/sys/class/drm").glob("card[0-9]*")):
            dev = card/"device"
            if not card.name[4:].isdigit() or not (dev/"gpu_busy_percent").exists():
                continue
            if (dev/"driver").resolve().name!="amdgpu":
                continue
            self.device = dev
            self.name = model_name(dev)
            self.pci = dev.resolve().name
            self.devices = {"/dev/dri/"+p.name for p in (dev/"drm").glob("*")}
            self.hw = next((dev/"hwmon").glob("hwmon*"),dev)
            major = number(dev/"ip_discovery/die/0/UVD/0/major")
            self.unified = (major or 0)>=4
            self.temps = {text(p):p.with_name(p.name.replace("label","input"))
                          for p in self.hw.glob("temp*_label")}
            return

    def tick(self,reset=False):
        if reset:
            self.history.clear()
        if self.handles and time.monotonic_ns()-self.last > 3_500_000_000:
            self.handles.clear()
            self.past.clear()
            self.result.clear()
        if self.device is None:
            return
        d = self.device
        self.busy = number(d/"gpu_busy_percent")
        self.used = number(d/"mem_info_vram_used")
        self.total = number(d/"mem_info_vram_total")
        if self.busy is None or self.used is None or not self.total:
            self.history.clear()
            return
        self.history.append([self.busy,round(self.used*100/self.total,2)])

    def summary(self):
        if not self.history:
            return {}
        # Both endpoints of the 24-second window, without scanning process FDs.
        return dict(name=self.name,usage=self.busy,used=self.used,total=self.total,
                    history=list(self.history)[-25:],watts=number(self.hw/"power1_average",1_000_000),
                    temp=number(self.temps["edge"],1000) if "edge" in self.temps else None)

    def snapshot(self, process_name):
        if not self.history:
            return {"unavailable":True,"rows":[],"history":[]}
        now = time.monotonic_ns()
        if now-self.last < 500_000_000:
            return self.result
        previous = self.past if now-self.last < 3_500_000_000 else {}
        if not self.handles or now-self.scan_time >= 3_500_000_000:
            self.handles = find_handles(self.devices)
            self.scan_time = now
        current = collect_clients(self.pci,self.handles)
        now = time.monotonic_ns()
        data,totals = calculate(current,previous,now-self.last,self.unified)
        self.last,self.past = now,current
        rows = []
        for pid,busy,mem in data:
            name = process_name(pid)
            if name and (busy or mem):
                rows.append([name,pid,busy,mem])
        ready = bool(previous and current)
        engines = []
        def add(key,label,hardware=None):
            value = hardware if hardware is not None else totals.get(key,0) if ready else None
            engines.append([label,value])
        add("gfx","3D 渲染")
        add("compute","计算")
        if self.unified:
            add("video","视频编解码",number(self.device/"vcn_busy_percent"))
        else:
            add("dec","视频解码")
            add("enc","视频编码")
        add("dma","数据拷贝")
        if "jpeg" in totals:
            add("jpeg","JPEG 解码")
        def temp(key):
            return number(self.temps[key],1000) if key in self.temps else None
        h = self.hw
        self.result = dict(name=self.name,usage=self.busy,used=self.used,total=self.total,
            history=list(self.history),rows=rows,engines=engines,ready=ready,
            temp=temp("edge"),hot=temp("junction"),memTemp=temp("mem"),
            watts=number(h/"power1_average",1_000_000),cap=number(h/"power1_cap",1_000_000),
            fan=number(h/"fan1_input"),coreMHz=number(h/"freq1_input",1_000_000),
            memMHz=number(h/"freq2_input",1_000_000))
        return self.result
