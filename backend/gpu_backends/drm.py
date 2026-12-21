# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Common Linux DRM device and descriptor helpers."""
import os

from ..system import read


def number(path, divisor=1):
    raw = read(path)
    return round(int(raw) / divisor) if raw.isdecimal() else None


def fields(raw):
    values = {}
    for line in raw.splitlines():
        key, _, value = line.partition(":")
        if key.startswith("drm-"):
            values[key[4:]] = value.strip()
    return values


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
