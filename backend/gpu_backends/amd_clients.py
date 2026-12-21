"""Per-client DRM fdinfo accounting for the AMDGPU backend."""
from collections import defaultdict
import os

from ..system import read


def parse_client(raw, pci, region="vram"):
    values = {}
    for line in raw.splitlines():
        key, _, value = line.partition(":")
        if key.startswith("drm-"):
            values[key[4:]] = value.strip()
    if (values.get("driver") != "amdgpu" or values.get("pdev") != pci
            or not values.get("client-id")):
        return None
    resident = values.get("resident-"+region, values.get("memory-"+region, "0")).split()
    try:
        vram = int(resident[0]) * {"KiB": 1024, "MiB": 1048576}.get(resident[-1], 1)
        counters = {k[7:]: int(v.split()[0]) for k, v in values.items()
                    if k.startswith("engine-") and v.endswith(" ns")}
    except (ValueError, IndexError):
        return None
    return values["client-id"], vram, counters


def find_handles(devices):
    handles = []
    if not devices:
        return handles
    for pid in sorted(int(p) for p in os.listdir("/proc") if p.isdecimal()):
        folder = f"/proc/{pid}/fd"
        try:
            descriptors = os.listdir(folder)
        except OSError:
            continue
        for fd in descriptors:
            try:
                if os.readlink(folder + "/" + fd) in devices:
                    handles.append((pid, fd))
            except OSError:
                continue
    return handles


def collect_clients(pci, handles, region="vram"):
    # Duplicate FDs and inherited descriptors can refer to the same DRM client.
    clients = {}
    for pid, fd in handles:
        item = parse_client(read(f"/proc/{pid}/fdinfo/{fd}"), pci, region)
        if item:
            cid, vram, counters = item
            clients.setdefault(cid, (pid, vram, counters))
    return clients


def calculate(current, previous, elapsed_ns, unified):
    by_pid = defaultdict(lambda: [0, defaultdict(int)])
    totals = defaultdict(int)
    for cid, (pid, vram, counters) in current.items():
        proc = by_pid[pid]
        proc[0] += vram
        if cid not in previous or elapsed_ns <= 0:
            continue
        before = previous[cid][2]
        for key, value in counters.items():
            # VCN 4 shares the same queue for hardware decode and encode.
            engine = "video" if unified and key in ("enc", "dec", "vcn") else key
            change = max(0, value - before.get(key, 0))
            proc[1][engine] += change
            totals[engine] += change

    def percent(t):
        return round(min(100, 100 * t / max(elapsed_ns, 1)), 2)

    # Independent engines may run concurrently. Rank by the busiest per PID.
    rows = [(pid, percent(max(times.values(), default=0)), vram)
            for pid, (vram, times) in by_pid.items()]
    return rows, {key: percent(value) for key, value in totals.items()}
