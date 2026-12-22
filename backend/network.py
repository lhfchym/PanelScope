# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Per-interface counters and on-demand process traffic."""
from collections import deque
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile
import time

from gi.repository import GLib

from .doctor import helper_status, network_helper
from .system import process_name, read


HELPER = network_helper()
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home()/".local/state"))/"panelscope"/"traffic.json"
SYS = Path("/sys/class/net")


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


def normalize_state(state):
    def pair(value):
        return (isinstance(value, list) and len(value) == 2 and
                all(type(n) is int and 0 <= n < 2**128 for n in value))

    if not isinstance(state, dict) or not isinstance(state.get("date"), str):
        return False
    try:
        state["date"] = datetime.strptime(state["date"], "%Y-%m-%d").date().isoformat()
    except ValueError:
        return False
    if not isinstance(state.get("boot"), str) or not all(pair(state.get(k)) for k in ("today", "month")):
        return False
    # Older versions have no per-interface day/month totals.
    for key in ("last", "by_today", "by_month"):
        table = state.get(key, {} if key != "last" else None)
        if not isinstance(table, dict) or not all(map(pair, table.values())):
            return False
    return True


class Traffic:
    def __init__(self, path=STATE):
        self.path = path
        self.boot = read("/proc/sys/kernel/random/boot_id")
        self.writable = True
        self.state = self.load()
        self.prev = {}
        self.last_save = 0

    def load(self):
        try:
            try:
                raw = self.path.read_bytes()
            except FileNotFoundError:
                return {}
            try:
                state = json.loads(raw)
                if normalize_state(state):
                    return state
            except (ValueError, RecursionError):
                pass
            # Never overwrite a damaged file unless its exact bytes are safe.
            with NamedTemporaryFile(dir=self.path.parent, prefix="traffic.invalid-",
                                    suffix=".json", delete=False) as backup:
                backup.write(raw)
        except OSError:
            self.writable = False
        return {}

    def update(self, totals, now, dt, physical=None):
        if physical is None:
            physical = totals
        s = self.state
        date = now.strftime("%Y-%m-%d")
        if date != s.get("date"):
            if date[:7] != s.get("date","")[:7]:
                s["month"] = [0,0]
                s["by_month"] = {}
            s.update(date=date, today=[0,0], by_today={})
        if self.boot != s.get("boot"):
            s.update(boot=self.boot, last={})
        rates = {}
        self.changes = {}
        for name,pair in totals.items():
            prev = self.prev.get(name, pair)
            self.changes[name] = delta(pair, prev)
            rates[name] = [round(x/dt) for x in self.changes[name]]
            change = delta(pair,s["last"].get(name,pair))
            for period in ("today", "month"):
                # Preserve pre-upgrade aggregate counters, including removed NICs.
                by_name = s.setdefault("by_" + period, {})
                by_name[name] = add(by_name.get(name, [0, 0]), change)
                if name in physical:
                    s[period] = add(s[period], change)
                else:
                    # An empty name cannot be an interface, so use it for virtual totals.
                    by_name[""] = add(by_name.get("", [0, 0]), change)
        self.prev = totals
        s["last"] = totals
        if time.monotonic()-self.last_save >= 60:
            self.save()
        return rates

    def cumulative(self, period, scope):
        by_name = self.state.get("by_" + period, {})
        if scope.startswith("if:"):
            return by_name.get(scope[3:], [0, 0])
        physical = self.state[period]
        return add(physical, by_name.get("", [0, 0])) if scope == "all" else physical

    def save(self):
        self.last_save = time.monotonic()
        if not self.writable:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state))
            tmp.replace(self.path)
        except OSError as exc:
            print("Could not save traffic data",exc,flush=True)


class ProcessNetwork:
    """Use KDE's installed PID/byte counter only while the network popup is in use."""
    def __init__(self):
        self.proc = None
        self.active_until = self.retry = 0
        self.issue = ''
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
                self.issue = ""
            except OSError as error:
                self.issue = ("helper-missing" if isinstance(error, FileNotFoundError)
                              else "helper-permission" if isinstance(error, PermissionError)
                              else "helper-failed")
                self.retry = now+15
                self.stop()

    def consume(self, stream, event):
        data = stream.read(65536)
        if data:
            *lines,self.buffer = (self.buffer+data).split(b"\n")
            for line in lines:
                fields = line.split(b"|")
                # KDE emits just the timestamp for an idle interval.
                if len(fields) == 1 and re.fullmatch(rb"\d\d:\d\d:\d\d", line):
                    self.rows.clear()
                    self.stamp = line
                    continue
                if len(fields) != 7 or fields[1:6:2] != [b"PID", b"IN", b"OUT"]:
                    continue
                try:
                    pid, rx, tx = map(int, fields[2::2])
                except ValueError:
                    continue
                if rx < 0 or tx < 0:
                    continue
                if self.stamp != fields[0]:
                    self.rows.clear()
                    self.stamp = fields[0]
                self.rows[pid] = [rx, tx]
                self.updated = time.monotonic()
            return True
        if data is None and not event & (GLib.IO_HUP | GLib.IO_ERR):
            return True
        if self.proc and stream is self.proc.stdout:
            if time.monotonic() < self.active_until:
                self.issue = ("helper-check" if helper_status(HELPER) == "unverified"
                              else "helper-failed")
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
        result = []
        unattributed = [0, 0]
        if time.monotonic()-self.updated > 2.5:
            return result, unattributed
        for pid,(rx,tx) in self.rows.items():
            if not (rx or tx):
                continue
            # KDE can report PID -1, and named processes may exit before
            # we read /proc. Keep both outside the sortable process rows.
            name = process_name(pid) if pid > 0 else ""
            if name:
                result.append([name,pid,rx,tx])
            else:
                unattributed = add(unattributed, (rx, tx))
        return result, unattributed


class Network:
    def __init__(self):
        self.traffic = Traffic()
        self.processes = ProcessNetwork()
        self.history = deque(maxlen=60)
        self.reset_interval()

    def reset_interval(self):
        self.pending_bytes = {}
        self.pending_physical = [0, 0]
        self.pending_seconds = 0

    def tick(self, now, elapsed, intermediate=False):
        if now > self.processes.active_until:
            self.processes.stop()
        self.devices = interfaces()
        self.physical = {n: v for n, v in self.devices.items() if (SYS/n/"device").exists()}
        self.virtual = {n: v for n, v in self.devices.items() if n not in self.physical}
        self.by_name = self.traffic.update(self.devices, datetime.now(), elapsed, self.physical)
        self.rates = self.aggregate(self.by_name, self.physical)
        if elapsed > 3:
            self.history.clear()
            self.reset_interval()
        # Keep subsecond rates live. History uses all bytes in the interval,
        # including counter resets between ticks, with one final rounding.
        self.pending_seconds += elapsed
        for name, pair in self.traffic.changes.items():
            self.pending_bytes[name] = add(self.pending_bytes.get(name, [0, 0]), pair)
            # Count a physical interface while it exists, even if unplugged
            # before the end of the history interval.
            if name in self.physical:
                self.pending_physical = add(self.pending_physical, pair)
        if not intermediate or not self.history:
            period = {name: [round(x/self.pending_seconds) for x in pair]
                      for name, pair in self.pending_bytes.items()}
            self.history.append(period)
            self.history_rates = [round(x/self.pending_seconds) for x in self.pending_physical]
            self.reset_interval()

    @staticmethod
    def aggregate(values, names):
        return [sum(values[n][i] for n in names) for i in (0, 1)]

    def catalog(self):
        return dict(devices=[dict(key=n, label=n, virtual=n in self.virtual)
                             for n in sorted(self.devices)])

    def snapshot(self, scope="", summary=False):
        selected = scope.removeprefix("if:") if scope.startswith("if:") else ""
        if scope not in ("", "all") and (not selected or selected not in self.devices):
            return dict(unavailable=True, nic=selected, history=[])
        names = [selected] if selected else self.devices if scope == "all" else self.physical
        rates = self.aggregate(self.by_name, names)
        if summary:
            return dict(down=rates[0], up=rates[1])
        routes = (line.split() for line in read("/proc/net/route").splitlines()[1:])
        name = next((r[0] for r in routes if len(r) > 1 and r[1] == "00000000"
                     and r[0] in names), next(iter(names), ""))
        nic = SYS / name
        speed = read(nic / "speed")
        rows, unattributed = self.processes.snapshot()
        data = dict(rows=rows, unattributed=unattributed, error=bool(self.processes.issue),
                    issue=self.processes.issue,
                    nic=name, count=len(names), speed=int(speed) if speed.isdecimal() else 0,
                    duplex=read(nic / "duplex"), connected=read(nic / "operstate") == "up",
                    rates=rates, totals=self.aggregate(self.devices, names), virtual=self.virtual,
                    today=self.traffic.cumulative("today", scope),
                    month=self.traffic.cumulative("month", scope))
        if scope == "all":
            data["history"] = [self.aggregate(row, row) for row in self.history]
        elif selected:
            data["history"] = [row.get(selected, [0, 0]) for row in self.history]
        return data

    def close(self):
        self.processes.stop()
        self.traffic.save()
