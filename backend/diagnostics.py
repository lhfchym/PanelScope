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
from tempfile import NamedTemporaryFile

from . import __version__
from .doctor import inspect, qtpaths, run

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
        if args.output is None:
            Path("build").mkdir(exist_ok=True)
            stream = NamedTemporaryFile(mode="w", dir="build", prefix="panelscope-diagnostics-",
                                        suffix=".json", delete=False)
            dest = Path(stream.name)
        else:
            dest = args.output
            stream = os.fdopen(os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w")
        with stream:
            stream.write(report)
        print(dest.absolute())
    except FileExistsError:
        parser.error("Report already exists. Choose a new file.")
    except OSError:
        parser.error("Cannot save report. Check the output directory.")


if __name__ == "__main__":
    main()
