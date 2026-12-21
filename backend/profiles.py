# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Typed, versioned settings shared by package generation and native dialogs."""
import json
import os
from pathlib import Path
import re
import stat
from urllib.parse import unquote, urlsplit

COMMON = dict(refreshChoice=1, historyChoice=2, rankChoice=0,
              mergeProcesses=True, freezeRanking=True, middleClick=0)
DISPLAY = dict(systemStyle=2, readoutLayout=2, primaryReading=0, secondaryReading=1,
               alertColors=False, warningLevel=80, criticalLevel=95)
OPTIONS = {
    "cpu": dict(DISPLAY, showTemperature=False, cpuBasis=0),
    "memory": dict(DISPLAY, memoryUnit=0),
    "network": dict(interfaceName="", includeVirtual=False, rateUnit=0, digits=1,
                    uploadFirst=False, twoRows=False, defaultPeriod=0),
    "gpu": dict(gpuDevice="", gpuStyle=0, gpuReadout=True, gpuPercent=False,
                coreColor="#4464ac", vramColor="#89501d", showEngines=True,
                readoutLayout=3, primaryReading=0, secondaryReading=2,
                coreAlerts=False, coreWarningLevel=80, coreCriticalLevel=95,
                vramAlerts=False, vramWarningLevel=80, vramCriticalLevel=95),
}
VERSION = 1
LIMIT = 16 * 1024
LEGACY = {"gpuReadout", "gpuPercent"}
MAXIMUM = {"refreshChoice": 3, "historyChoice": 2, "rankChoice": 2, "middleClick": 2,
           "systemStyle": 2, "readoutLayout": 3, "cpuBasis": 1, "memoryUnit": 1,
           "gpuStyle": 2, "rateUnit": 3, "digits": 2, "defaultPeriod": 2}


def defaults(widget):
    return {key: value for key, value in {**COMMON, **OPTIONS[widget]}.items() if key not in LEGACY}


def valid(widget, values):
    schema = defaults(widget)
    if not isinstance(values, dict) or values.keys() != schema.keys():
        return False
    for key, default in schema.items():
        value = values[key]
        if type(value) is not type(default):
            return False
        if type(value) is int:
            if key.lower().endswith("level"):
                if not 1 <= value <= 100:
                    return False
            elif key in ("primaryReading", "secondaryReading"):
                limit = 8 if widget == "gpu" else 1 if widget == "cpu" and key == "primaryReading" else 2
                if not 0 <= value <= limit:
                    return False
            elif not 0 <= value <= MAXIMUM[key]:
                return False
        if isinstance(value, str):
            if key.endswith("Color"):
                if not re.fullmatch("#[0-9a-fA-F]{6}", value):
                    return False
            elif len(value) > 128 or "/" in value or not value.isprintable():
                return False
    if "primaryReading" in values and values["primaryReading"] == values["secondaryReading"]:
        return False
    for warning in ("warningLevel", "coreWarningLevel", "vramWarningLevel"):
        critical = warning.replace("warning", "critical").replace("Warning", "Critical")
        if warning in values and values[warning] >= values[critical]:
            return False
    return True


def read_document(path):
    # Reject FIFOs, symlinks and large inputs before parsing user-selected files.
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "rb") as fp:
        info = os.fstat(fp.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_size > LIMIT:
            raise ValueError
        data = fp.read(LIMIT+1)
    if len(data) > LIMIT:
        raise ValueError
    return json.loads(data)


def transfer(action, widget, url, payload):
    """Only create new profile files and return validated options, never raw contents."""
    try:
        parsed = urlsplit(url)
        path = Path(unquote(parsed.path))
        if (widget not in OPTIONS or parsed.scheme != "file" or parsed.netloc or parsed.query
                or parsed.fragment or not path.is_absolute() or not path.name.endswith(".panelscope.json")):
            return {"error": "path"}
        if action == "export" and len(payload) <= LIMIT:
            values = json.loads(payload)
            if not valid(widget, values):
                return {"error": "invalid"}
            data = dict(format="PanelScope", version=VERSION, widget=widget, settings=values)
            with os.fdopen(os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600), "w") as fp:
                json.dump(data, fp, indent=2, sort_keys=True)
                fp.write("\n")
            return {"saved": True}
        if action == "import":
            doc = read_document(path)
            if (not isinstance(doc, dict) or doc.get("format") != "PanelScope" or
                    type(doc.get("version")) is not int or doc["version"] != VERSION):
                return {"error": "invalid"}
            if doc.get("widget") != widget:
                return {"error": "widget"}
            if valid(widget, doc.get("settings")):
                return {"settings": doc["settings"]}
        return {"error": "invalid"}
    except FileExistsError:
        return {"error": "exists"}
    except (ValueError, RecursionError):
        return {"error": "invalid"}
    except OSError:
        return {"error": "io"}
