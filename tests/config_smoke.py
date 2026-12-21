# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise Plasma's real configuration dialog in a disposable Bubblewrap session."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from desktop_smoke import ready, run

ROOT = Path(__file__).resolve().parents[1]
LAB = Path("build/desktop")
# These hooks are injected into a temporary copy only.
OPEN = """
    Timer {
        interval: 1200
        running: root.metric === "gpu"
        onTriggered: root.Plasmoid.internalAction("configure").trigger()
    }
"""
EDIT = """
    property Timer tester: Timer {
        interval: 450
        running: true
        onTriggered: {
            let dialog = page
            while (dialog && !dialog.isConfigurationChanged) dialog = dialog.parent
            if (!dialog) throw new Error("Plasma configuration window missing")
            dialog.grabToImage(result => {
                result.saveToFile("/control/general.png")
                edit(dialog)
            })
        }
        function edit(dialog) {
            if (page.cfg_refreshChoice !== 1) throw new Error("Unexpected default")
            page.cfg_refreshChoice = 0
            page.restoreDefaults()
            if (page.cfg_refreshChoice !== 1) throw new Error("Reset failed")
            page.cfg_refreshChoice = 0
            page.cfg_rankChoice = 2
            page.cfg_mergeProcesses = false
            if (!dialog.isConfigurationChanged()) throw new Error("Settings not dirty")
            dialog.saveConfig()
            Qt.callLater(() => dialog.open(configDialog.configModel.get(1)))
        }
    }
"""


SECTIONS = {
    "cpu": ("ConfigSystem", {"systemStyle": 1, "readoutLayout": 3, "primaryReading": 1,
                         "secondaryReading": 2, "cpuBasis": 1, "alertColors": True,
                         "warningLevel": 35, "criticalLevel": 85}, 118),
    "memory": ("ConfigSystem", {"readoutLayout": 3, "primaryReading": 2,
                                "alertColors": True, "warningLevel": 40, "criticalLevel": 50}, 82),
    "network": ("ConfigNetwork", {"interfaceName": "br0", "twoRows": True, "rateUnit": 3,
                                   "digits": 2, "uploadFirst": True, "defaultPeriod": 2}, 144),
    "gpu": ("ConfigGpu", {"gpuDevice": "mock1", "gpuStyle": 1, "readoutLayout": 2,
                         "primaryReading": 7, "secondaryReading": 1, "coreColor": "#317435",
                         "showEngines": False, "coreAlerts": True, "coreWarningLevel": 65,
                         "coreCriticalLevel": 85, "vramAlerts": True, "vramWarningLevel": 35,
                         "vramCriticalLevel": 45}, 126),
}

DISPLAY_CHECK = """
                if (style.currentIndex !== 2 || layoutChoice.currentIndex !== 2)
                    throw new Error("Unexpected graph defaults")
                for (const graph of [1, 2]) {
                    style.currentIndex = graph
                    for (const layout of [0, 1, 2, 3]) {
                        layoutChoice.currentIndex = layout
                        if (primary.visible !== (layout !== 0) || secondary.visible !== (layout === 3))
                            throw new Error("Wrong reading controls")
                    }
                }
                primary.activated(1)
                if (primary.currentIndex !== 1 || secondary.currentIndex !== 0 || secondary.count !== 2)
                    throw new Error("Secondary reading did not follow primary")
                secondary.activated(1)
                if (page.cfg_secondaryReading !== 2) throw new Error("Secondary selection failed")
                style.currentIndex = 0
                if (layoutChoice.visible || primary.visible || secondary.visible)
                    throw new Error("Ring should not have graph layout controls")
                page.restoreDefaults()
"""

GPU_CHECK = """
                if (style.currentIndex !== 0 || layoutChoice.currentIndex !== 3 || primary.count !== 9)
                    throw new Error("Unexpected GPU defaults")
                for (const graph of [0, 1]) {
                    style.currentIndex = graph
                    for (const layout of [0, 1, 2, 3]) {
                        layoutChoice.currentIndex = layout
                        if (primary.visible !== (layout !== 0) || secondary.visible !== (layout === 3))
                            throw new Error("Wrong GPU reading controls")
                    }
                }
                primary.activated(2)
                if (primary.currentIndex !== 2 || secondary.currentIndex !== 0 || secondary.count !== 8)
                    throw new Error("GPU memory swap failed")
                secondary.activated(1)
                if (page.cfg_secondaryReading !== 1) throw new Error("GPU secondary selection failed")
                style.currentIndex = 2
                if (layoutChoice.visible || primary.visible || secondary.visible)
                    throw new Error("GPU ring should not have graph layout controls")
                page.restoreDefaults()
"""

DETAIL = """
    property Timer tester: Timer {
        interval: 600
        running: true
        onTriggered: {
            let dialog = page
            while (dialog && !dialog.isConfigurationChanged) dialog = dialog.parent
            if (!dialog) throw new Error("Missing settings page")
            dialog.grabToImage(result => {
                result.saveToFile("/control/NAME.png")
                DISPLAY_CHECK
                const values = VALUES
                for (let key of Object.keys(values)) page["cfg_"+key] = values[key]
                if (!dialog.isConfigurationChanged()) throw new Error("Specific settings not dirty")
                page.restoreDefaults()
                if (dialog.isConfigurationChanged()) throw new Error("Reset of specific settings failed")
                for (let key of Object.keys(values)) page["cfg_"+key] = values[key]
                capture.start()
            })
        }
    }
    property Timer edited: Timer {
        id: capture
        interval: 350
        onTriggered: {
            let dialog = page
            while (dialog && !dialog.isConfigurationChanged) dialog = dialog.parent
            dialog.grabToImage(result => {
                result.saveToFile("/control/NAME-edited.png")
                dialog.saveConfig()
                console.info("PanelScope-config-applied")
            })
        }
    }
"""


def inject(name, code):
    path = Path(name)
    original = path.read_text()
    path.write_text(original.rstrip()[:-1]+code+"}\n")
    return original


def exercise(widget):
    section, values, width = SECTIONS[widget]
    original = inject("ui/main.qml", OPEN.replace('"gpu"', json.dumps(widget)))
    checks = {"ConfigSystem": DISPLAY_CHECK, "ConfigGpu": GPU_CHECK}
    detail = DETAIL.replace("DISPLAY_CHECK", checks.get(section, ""))
    inject("ui/config/"+section+".qml", detail.replace("NAME", widget).replace("VALUES", json.dumps(values)))
    inject("ui/config/ConfigGeneral.qml", EDIT)
    feed = Path("ui/Feed.qml")
    feed.write_text(feed.read_text().replace(
        "snapshot = JSON.parse(reply.value)",
        'snapshot = JSON.parse(reply.value)\n            console.info("PanelScope-feed", poll.mode, poll.refreshMs)'))
    child = subprocess.Popen(["./dev.sh", "desktop", "--headless", "--mock", "--scenario", "dual"])
    log = LAB/"session.log"
    try:
        ready(child)
        for _ in range(70):
            if "PanelScope-config-applied" in log.read_text():
                break
            time.sleep(.1)
        assert "PanelScope-config-applied" in log.read_text()
        expected = {"cpu": "cpuSummary:frequency", "memory": "ramSummary", "network": "netSummary:if:br0",
                    "gpu": "gpuSummarySensors:mock1"}[widget]
        for _ in range(30):
            if "PanelScope-feed "+expected+" 500" in log.read_text():
                break
            time.sleep(.1)
        assert "PanelScope-feed "+expected+" 500" in log.read_text(), expected
        live = json.loads(run("status").stdout)["panels"][0]["widgets"]
        assert next(w["width"] for w in live if w["type"].endswith("."+widget)) == width, live
        Path("ui/main.qml").write_text(original)
        status = json.loads(run("reload").stdout)
        assert status["generation"] == 2
        cfg = (LAB/"profile/.config/plasma-org.kde.plasma.desktop-appletsrc").read_text()
        for entry in ("rankChoice=2", "refreshChoice=0", "mergeProcesses=false"):
            assert cfg.count(entry) == 1, entry
        for key, value in values.items():
            value = str(value).lower() if isinstance(value, bool) else str(value)
            assert key+"="+value in cfg, key
        widgets = status["panels"][0]["widgets"]
        assert next(w["width"] for w in widgets if w["type"].endswith("."+widget)) == width
        assert not re.search("error when loading applet|ReferenceError|TypeError|"
                             "Binding loop|Unable to assign|is not installed", log.read_text())
        print(widget, "native configuration and persistence passed")
    finally:
        if child.poll() is None:
            run("stop", check=False)
        child.wait(timeout=12)
        if log.exists():
            for line in log.read_text().splitlines():
                if any(x in line for x in ("qml:", ".qml", "KConfig")) and "portal" not in line and "PanelScope-feed" not in line:
                    print(line)
        for image in (LAB/"control").glob("*.png"):
            (ROOT/"build").mkdir(exist_ok=True)
            shutil.copy2(image, ROOT/"build"/("config-"+image.name))


def run_test(widget):
    with tempfile.TemporaryDirectory(prefix="panelscope-config-") as tmp:
        for name in ("backend", "tools", "ui"):
            shutil.copytree(ROOT/name, Path(tmp)/name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("dev.sh", "stage.py"):
            shutil.copy2(ROOT/name, tmp)
        os.chdir(tmp)
        exercise(widget)


if __name__ == "__main__":
    for widget in sys.argv[1:] or SECTIONS:
        run_test(widget)
