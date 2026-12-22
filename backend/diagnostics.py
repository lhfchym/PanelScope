# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build an allowlisted support report without serializing telemetry or log lines."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import re

from . import __version__
from .doctor import inspect, qtpaths, run
from .output import write_report

# Only these category names can leave the journal reader.
CATEGORIES = (
    ("permission", ("permission denied", "permissionerror", "operation not permitted")),
    ("dependency", ("modulenotfounderror", "importerror", "no such file or directory")),
    ("traffic_storage", ("could not save traffic data", "流量统计保存失败")),
    ("network_helper", ("ksgrd_network_helper",)),
    ("session_bus", ("dbusexception", "org.freedesktop.dbus.error")),
    ("exception", ("traceback (most recent call last)",)),
    ("service_failure", ("failed with result", "main process exited")),
)


def summarize(log):
    if log is None:
        return {"available": False}
    counts = Counter()
    for line in log.splitlines():
        line = line.lower()
        for key, patterns in CATEGORIES:
            if any(part in line for part in patterns):
                counts[key] += 1
                break
    return {"available": True, "matches": dict(counts)}


def version(text):
    match = re.match(r"^([0-9]{1,3}\.[0-9]{1,3})(?:\D|$)", text or "")
    return match.group(1) if match else None


def generate():
    status = inspect()
    journal = run("journalctl", "--user", "-u", "panelscope.service", "-q",
                  "--no-pager", "--output=cat", "-n", "100")
    session = os.getenv("XDG_SESSION_TYPE")
    return {
        "format": "PanelScope diagnostics",
        "schema": 1,
        "version": __version__,
        "environment": {
            "isolated_desktop": "PANELSCOPE_PARENT_NS" in os.environ,
            "python": version(platform.python_version()),
            "linux": version(platform.release()),
            "qt": version(qtpaths("--qt-version")),
            "kde_session_major": os.getenv("KDE_SESSION_VERSION")
            if os.getenv("KDE_SESSION_VERSION") in ("5", "6") else None,
            "session": session if session in ("x11", "wayland") else "unknown",
        },
        "missing": sorted(k for k, ok in status["required"].items() if not ok),
        "systemd_unit_active": status["service"],
        "gpu_drivers": status["drivers"],
        "network_helper": status["network"],
        "recent_service_log": summarize(journal),
    }


def formatted():
    return json.dumps(generate(), indent=2, sort_keys=True) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Save a new private PanelScope support report locally")
    parser.add_argument("--output", type=Path, help="new JSON file (default: unique name in build/)")
    args = parser.parse_args()
    try:
        report = formatted()
        print(write_report(args.output, "panelscope-diagnostics", report.encode()))
    except FileExistsError:
        parser.error("Report already exists. Choose a new file.")
    except OSError:
        parser.error("Cannot save report. Check the output directory.")


if __name__ == "__main__":
    main()
