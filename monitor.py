#!/usr/bin/python3
"""Local Plasma telemetry. Only aggregate device counters survive a restart."""
from collections import deque
from datetime import datetime
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import time

from gpu import GPU
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib, GLibUnix

BUS = "org.panelscope.Monitor"


def network_helper():
    name = "ksgrd_network_helper"
    for folder in ("libexec/ksysguard", "lib*/libexec/ksysguard",
                   "lib/*/libexec/ksysguard", "lib*/ksysguard", "libexec"):
        for path in Path("/usr").glob(folder + "/" + name):
            if path.is_file() and os.access(path, os.X_OK):
                return str(path)
    return shutil.which(name) or name


HELPER = network_helper()
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home()/".local/state"))/"panelscope"/"traffic.json"
SYS = Path("/sys/class/net")
TICKS = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")


def read(path, default=""):
    try:
        with open(path, errors="replace") as f:
            return f.read().strip()
    except OSError:
        return default


def cpu_times():
    result = []
    for line in read("/proc/stat").splitlines():
        if not line.startswith("cpu"):
            break
        t = list(map(int, line.split()[1:9]))
        result.append((sum(t), t[3]+t[4]))
    return result


def usage(new, old):
    total = new[0]-old[0]
    return round(max(0, min(100, 100*(1-(new[1]-old[1])/total))), 1) if total > 0 else 0


def mem_info():
    m = {s.split(":")[0]: int(s.split()[1])*1024 for s in read("/proc/meminfo").splitlines()}
    used = m["MemTotal"] - m["MemAvailable"]
    return dict(total=m["MemTotal"], used=used, available=m["MemAvailable"],
                cache=m["Cached"]+m.get("SReclaimable", 0)-m.get("Shmem", 0),
                free=m["MemFree"], shared=m.get("Shmem", 0), swap=m["SwapTotal"],
                swapped=m["SwapTotal"]-m["SwapFree"], percent=round(100*used/m["MemTotal"], 1))


def temperature_path():
    for d in Path("/sys/class/hwmon").glob("hwmon*"):
        if read(d/"name") in ("k10temp", "coretemp", "zenpower"):
            return d/"temp1_input"


def interfaces():
    result = {}
    for line in read("/proc/net/dev").splitlines()[2:]:
        name, rest = line.rsplit(":", 1)
        name = name.strip()
        if name != "lo" and not name.startswith("veth"):
            fields = rest.split()
            result[name] = [int(fields[0]), int(fields[8])]
    return result


def delta(now, before):
    return [n-p if n >= p else n for n,p in zip(now,before)]


def add(a,b):
    return [a[0]+b[0], a[1]+b[1]]


class Traffic:
    def __init__(self, path=STATE):
        self.path = path
        self.boot = read("/proc/sys/kernel/random/boot_id")
        try:
            self.state = json.loads(read(path))
        except ValueError:
            self.state = {}
        self.prev = {}
        self.last_save = 0

    def update(self, totals, now, dt):
        s = self.state
        date = now.strftime("%Y-%m-%d")
        if date != s.get("date"):
            if date[:7] != s.get("date","")[:7]:
                s["month"] = [0,0]
            s.update(date=date, today=[0,0])
        if self.boot != s.get("boot"):
            s.update(boot=self.boot, last={})
        rates = {}
        for name,pair in totals.items():
            prev = self.prev.get(name, pair)
            rates[name] = [round(x/dt) for x in delta(pair,prev)]
            change = delta(pair,s["last"].get(name,pair))
            s["today"] = add(s["today"], change)
            s["month"] = add(s["month"], change)
        self.prev = totals
        s["last"] = totals
        if time.monotonic()-self.last_save >= 60:
            self.save()
        return rates

    def save(self):
        self.last_save = time.monotonic()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state))
            tmp.replace(self.path)
        except OSError as exc:
            print("流量统计保存失败",exc,flush=True)


class ProcessNetwork:
    """Use KDE's installed PID/byte counter only while the network popup is in use."""
    def __init__(self):
        self.proc = None
        self.active_until = self.retry = 0
        self.clear()

    def clear(self):
        self.rows = {}
        self.buffer = b""
        self.stamp = ""
        self.updated = 0

    def activate(self):
        now = time.monotonic()
        self.active_until = now + 2.8
        if self.proc is None and now >= self.retry:
            self.clear()
            try:
                self.proc = subprocess.Popen([HELPER], stdin=subprocess.DEVNULL,
                                             stdout=subprocess.PIPE, bufsize=0)
                os.set_blocking(self.proc.stdout.fileno(), False)
                GLib.io_add_watch(self.proc.stdout, GLib.PRIORITY_DEFAULT,
                                  GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self.consume)
            except OSError:
                self.retry = now+15

    def consume(self, stream, event):
        data = stream.read(65536)
        if data:
            *lines,self.buffer = (self.buffer+data).split(b"\n")
            for line in lines:
                fields = line.split(b"|")
                if len(fields)==7 and fields[1:6:2]==[b"PID",b"IN",b"OUT"]:
                    if self.stamp != fields[0]:
                        self.rows = {}
                        self.stamp = fields[0]
                    pid,rx,tx = map(int,fields[2::2])
                    self.rows[pid] = [rx,tx]
                    self.updated = time.monotonic()
            return True
        if data is None and not event & (GLib.IO_HUP | GLib.IO_ERR):
            return True
        if self.proc and stream is self.proc.stdout:
            if time.monotonic() < self.active_until:
                self.retry = time.monotonic()+15
            self.stop()
        return False

    def stop(self):
        if self.proc:
            p,self.proc = self.proc,None
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(timeout=.3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            self.clear()

    def snapshot(self):
        self.activate()
        if time.monotonic()-self.updated > 2.5:
            return []
        result = []
        for pid,(rx,tx) in self.rows.items():
            if pid <= 0 or not (rx or tx):
                continue
            name = process_name(pid)
            if name:
                result.append([name,pid,rx,tx])
        return result


def process_name(pid):
    try:
        name = os.path.basename(os.readlink(f"/proc/{pid}/exe")).removesuffix(" (deleted)")
    except OSError:
        name = read(f"/proc/{pid}/comm")
    return name.encode("utf8","replace").decode()[:80]


class Processes:
    def __init__(self):
        self.previous = {}
        self.last = 0
        self.rows = []

    def sample(self, mode, cpus):
        now = time.monotonic()
        dt = now-self.last
        if dt > .6:
            self.last = now
            ticks,rows = {},[]
            for pid in os.listdir("/proc"):
                if not pid.isdecimal():
                    continue
                stat = read("/proc/"+pid+"/stat").rpartition(") ")[2].split()
                if len(stat)<22 or int(stat[21])<=0:
                    continue
                key = (pid,stat[19])
                ticks[key] = int(stat[11])+int(stat[12])
                cpu = 100*(ticks[key]-self.previous.get(key,ticks[key]))/(dt*TICKS*cpus) if dt<4 else 0
                # Private resident estimate. Avoid summing shared pages across browser workers.
                pages = read("/proc/"+pid+"/statm").split()
                if len(pages)<3:
                    continue
                ram = max(0,int(pages[1])-int(pages[2]))*PAGE
                name = process_name(pid)
                if name:
                    rows.append([name,int(pid),round(cpu,3),ram])
            self.previous,self.rows = ticks,rows
        col = 2 if mode=="cpu" else 3
        return [[r[0],r[1],r[col],0] for r in self.rows if r[col]>0]


class Monitor(dbus.service.Object):
    def __init__(self, bus):
        super().__init__(bus, "/Panel")
        self.history = deque(maxlen=60)
        self.traffic = Traffic()
        self.net = ProcessNetwork()
        self.procs = Processes()
        self.gpu = GPU()
        self.temp = temperature_path()
        self.last = time.monotonic()-1
        self.times = cpu_times()
        self.tick()

    def tick(self):
        now = time.monotonic()
        dt,self.last = max(.1,now-self.last),now
        if dt>3:
            self.history.clear()
        if now>self.net.active_until:
            self.net.stop()
        times = cpu_times()
        self.cores = [usage(n,p) for n,p in zip(times,self.times)]
        self.times = times
        self.mem = mem_info()
        self.gpu.tick(reset=dt>3)
        all_if = interfaces()
        physical = {n:v for n,v in all_if.items() if (SYS/n/"device").exists()}
        self.virtual = {n:v for n,v in all_if.items() if n not in physical}
        rates = self.traffic.update(physical,datetime.now(),dt)
        self.speeds = {n:dict(down=x,up=y,downTotal=physical[n][0],upTotal=physical[n][1])
                       for n,(x,y) in rates.items()}
        self.speed = [sum(v[i] for v in rates.values()) for i in (0,1)]
        self.totals = [sum(v[i] for v in physical.values()) for i in (0,1)]
        self.history.append([self.cores[0],self.mem["percent"],*self.speed])
        return True

    @dbus.service.method(BUS, in_signature="s", out_signature="s")
    def Snapshot(self, mode):
        if mode=="gpuSummary":
            return json.dumps(self.gpu.summary())
        if mode=="gpu":
            return json.dumps(self.gpu.snapshot(process_name),separators=(",",":"))
        if mode=="compact":
            return json.dumps(dict(cpu=self.cores[0], ram=self.mem["percent"],
                                   down=self.speed[0], up=self.speed[1]))
        if mode not in ("cpu","ram","net"):
            return "{}"
        index = {"cpu":0,"ram":1,"net":2}[mode]
        data = dict(history=[row[index:index+(2 if mode=="net" else 1)] for row in self.history])
        if mode=="net":
            names = list(self.speeds)
            preferred = [r.split()[0] for r in read("/proc/net/route").splitlines()[1:]
                         if r.split()[1]=="00000000" and r.split()[0] in names]
            name = next(iter(preferred or names),"")
            nic = SYS/name
            speed = read(nic/"speed")
            data.update(rows=self.net.snapshot(), error=time.monotonic()<self.net.retry,
                        nic=name, count=len(names), speed=int(speed) if speed.isdecimal() else 0,
                        duplex=read(nic/"duplex"), connected=read(nic/"operstate")=="up",
                        rates=self.speed, totals=self.totals, virtual=self.virtual,
                        today=self.traffic.state["today"], month=self.traffic.state["month"])
        else:
            data["rows"] = self.procs.sample(mode,max(1,len(self.cores)-1))
            if mode=="cpu":
                mhz = [float(line.split(":")[1]) for line in read("/proc/cpuinfo").splitlines()
                       if line.startswith("cpu MHz")]
                data.update(usage=self.cores[0], cores=self.cores[1:], load=os.getloadavg(),
                            ghz=sum(mhz)/max(1,len(mhz))/1000,
                            temp=round(int(read(self.temp,"0"))/1000) if self.temp else 0)
            else:
                data.update(self.mem)
        return json.dumps(data,separators=(",",":"))


if __name__=="__main__":
    os.umask(0o077)
    DBusGMainLoop(set_as_default=True)
    name = dbus.service.BusName(BUS,bus=dbus.SessionBus(),do_not_queue=True)
    monitor = Monitor(name)
    loop = GLib.MainLoop()
    GLib.timeout_add(1000,monitor.tick)
    GLibUnix.signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,loop.quit)
    try:
        loop.run()
    finally:
        monitor.net.stop()
        monitor.traffic.save()
