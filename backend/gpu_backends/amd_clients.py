# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Per-client DRM fdinfo accounting for the AMDGPU backend."""
from collections import defaultdict

from ..system import read
from .drm import fields


def parse_client(raw, pci, region="vram"):
    values = fields(raw)
    if (values.get("driver") != "amdgpu" or values.get("pdev") != pci
            or not values.get("client-id")):
        return None
    resident = values.get("resident-"+region, values.get("memory-"+region))
    vram = None
    try:
        if resident is not None:
            parts = resident.split()
            vram = int(parts[0]) * {"KiB": 1024, "MiB": 1048576}.get(parts[-1], 1)
        counters = {k[7:]: int(v.split()[0]) for k, v in values.items()
                    if k.startswith("engine-") and v.endswith(" ns")}
    except (ValueError, IndexError):
        return None
    return values["client-id"], vram, counters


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
        proc[0] = None if vram is None or proc[0] is None else proc[0] + vram
        if cid not in previous or previous[cid][0] != pid or elapsed_ns <= 0:
            continue
        before = previous[cid][2]
        for key, value in counters.items():
            # VCN 4 shares the same queue for hardware decode and encode.
            engine = "video" if unified and key in ("enc", "dec", "vcn") else key
            # DRM may briefly report a smaller cumulative value. The caller
            # retains current as its next baseline, so preserve the high mark.
            if key not in before:
                continue
            last = before[key]
            counters[key] = max(last, value)
            change = counters[key] - last
            proc[1][engine] += change
            totals[engine] += change

    def percent(t):
        return round(min(100, 100 * t / max(elapsed_ns, 1)), 2)

    # Independent engines may run concurrently. Rank by the busiest per PID.
    rows = [(pid, percent(max(times.values())) if times else None, vram)
            for pid, (vram, times) in by_pid.items()]
    return rows, {key: percent(value) for key, value in totals.items()}
