# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""CPU, memory and process counters from procfs and hwmon."""
import os
from pathlib import Path
import time

TICKS = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")


def read(path, default=""):
    try:
        with open(path, errors="replace") as f:
            return f.read().strip()
    except OSError:
        return default


def cpu_times():
    result = {}
    for line in read("/proc/stat").splitlines():
        if not line.startswith("cpu"):
            break
        fields = line.split()
        t = list(map(int, fields[1:9]))
        result[fields[0]] = (sum(t), t[3]+t[4])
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
        if dt > .4:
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


class System:
    def __init__(self):
        self.processes = Processes()
        self.temp = temperature_path()
        self.times = cpu_times()
        self.history_time = self.times["cpu"]

    def tick(self, intermediate=False):
        times = cpu_times()
        if "cpu" not in times:
            raise OSError("Missing CPU counters")
        memory = mem_info()
        if not intermediate:
            self.history_cpu = usage(times["cpu"], self.history_time)
            self.history_time = times["cpu"]
        self.cpu = usage(times["cpu"], self.times["cpu"])
        keys = [key for key in times if key[3:].isdecimal()]
        self.core_ids = [int(key[3:]) for key in keys]
        self.cores = [usage(times[k], self.times[k]) if k in self.times else None for k in keys]
        self.times = times
        self.memory = memory
        self._temp = None
        self._ghz = None

    def temperature(self):
        if self._temp is None:
            self._temp = read(self.temp) if self.temp else ""
        return round(int(self._temp)/1000) if self._temp.isdecimal() else None

    def frequency(self):
        # Only read cpuinfo when a visible reading needs it, once per sample.
        if self._ghz is None:
            mhz = [float(line.split(":")[1]) for line in read("/proc/cpuinfo").splitlines()
                   if line.startswith("cpu MHz")]
            self._ghz = sum(mhz)/len(mhz)/1000 if mhz else 0
        return self._ghz or None

    def snapshot(self, mode):
        rows = self.processes.sample(mode, max(1, len(self.cores)))
        if mode == "ram":
            return dict(self.memory, rows=rows)
        return dict(rows=rows, usage=self.cpu, cores=self.cores, coreIds=self.core_ids, load=os.getloadavg(),
                    ghz=self.frequency(),
                    temp=self.temperature())
