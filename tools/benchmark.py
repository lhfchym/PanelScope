# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Measure the collector alone on a disposable session bus, never the login service."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import dbus

BUS = "org.panelscope.Monitor"


def counters(pid):
    values = Path(f"/proc/{pid}/stat").read_text().rpartition(") ")[2].split()
    return ((int(values[11])+int(values[12])) / os.sysconf("SC_CLK_TCK"),
            int(values[21])*os.sysconf("SC_PAGE_SIZE") / 1048576)


def measure(child, args):
    bus = dbus.SessionBus()
    for _ in range(80):
        if child.poll() is not None:
            raise RuntimeError("Private collector exited")
        if bus.name_has_owner(BUS):
            break
        time.sleep(.05)
    daemon = bus.get_object("org.freedesktop.DBus", "/org/freedesktop/DBus", introspect=False)
    if int(daemon.GetConnectionUnixProcessID(BUS, dbus_interface="org.freedesktop.DBus")) != child.pid:
        raise RuntimeError("Unexpected collector owner")
    obj = bus.get_object(BUS, "/Panel", introspect=False)
    modes = ["cpuSummary", "ramSummary", "compact", "gpuSummary"]
    if args.details:
        modes.extend(["cpu", "ram", "gpu"])
    durations = []
    start_cpu, peak = counters(child.pid)
    start = time.monotonic()
    for i in range(args.seconds):
        for mode in modes * args.copies:
            before = time.monotonic()
            obj.Snapshot(mode, dbus_interface=BUS, timeout=3)
            durations.append((time.monotonic()-before)*1000)
        peak = max(peak, counters(child.pid)[1])
        time.sleep(max(0, start+i+1-time.monotonic()))
    elapsed = time.monotonic()-start
    cpu, rss = counters(child.pid)
    print(json.dumps(dict(seconds=round(elapsed, 2), calls=len(durations), cpu_percent=round(
        100*(cpu-start_cpu)/elapsed, 2), rss_mib=round(rss, 2), peak_rss_mib=round(peak, 2),
        mean_call_ms=round(sum(durations)/len(durations), 3),
        p95_call_ms=round(sorted(durations)[int(.95*len(durations))], 3))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=15)
    parser.add_argument("--copies", type=int, default=1)
    parser.add_argument("--details", action="store_true", help="also sample CPU, RAM and GPU details")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 3600 or not 1 <= args.copies <= 16:
        parser.error("Use 1–3600 seconds and 1–16 copies")
    with TemporaryDirectory() as state:
        child = subprocess.Popen([sys.executable, "monitor.py"], env=dict(os.environ, XDG_STATE_HOME=state))
        try:
            measure(child, args)
        finally:
            if child.poll() is None:
                child.terminate()
            child.wait(timeout=5)


if __name__ == "__main__":
    main()
