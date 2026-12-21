# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Use the real Plasma settings page to export, reject, reset and import."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from config_smoke import ROOT, LAB, OPEN, EDIT, inject
from desktop_smoke import ready, run

TRANSFER = """
    property Timer transferTest: Timer {
        interval: 350
        repeat: true
        running: true
        property int step: 0
        onTriggered: {
            if (page.busy) return
            const url = "file:///control/widget.panelscope.json"
            if (step > 0 && page.error && step !== 2) throw new Error(page.message)
            let dialog = page
            while (dialog && !dialog.isConfigurationChanged) dialog = dialog.parent
            switch(step++) {
            case 0:
                if (page.cfg_refreshChoice !== 0) throw new Error("General config missing")
                page.cfg_primaryReading = 7
                page.transfer("export", url)
                break
            case 1:
                page.transfer("export", url)
                break
            case 2:
                if (!page.error) throw new Error("Overwrite accepted")
                page.stage(page.defaults)
                if (page.cfg_refreshChoice !== 1 || page.cfg_primaryReading !== 0)
                    throw new Error("Reset failed")
                page.transfer("import", url)
                break
            case 3:
                stop()
                if (page.cfg_primaryReading !== 7 || page.cfg_refreshChoice !== 0 || !dialog.isConfigurationChanged())
                    throw new Error("Import failed")
                dialog.grabToImage(result => {
                    result.saveToFile("/control/settings.png")
                    dialog.saveConfig()
                    console.info("PanelScope-transfer-ok")
                    Qt.callLater(() => dialog.open(configDialog.configModel.get(3)))
                })
            }
        }
    }
"""


DIAGNOSTICS = """
    property Timer diagnosticTest: Timer {
        interval: 450
        running: true
        repeat: true
        property bool requested: false
        onTriggered: {
            if (!requested) {
                requested = true
                page.generate()
                return
            }
            if (page.pending) return
            stop()
            if (page.failed || JSON.parse(report.text).schema !== 1)
                throw new Error("Report unavailable")
            let dialog = page
            while (dialog && !dialog.isConfigurationChanged) dialog = dialog.parent
            if (dialog.isConfigurationChanged()) throw new Error("Report changed settings")
            dialog.grabToImage(result => {
                result.saveToFile("/control/diagnostics.png")
                console.info("PanelScope-report-ok")
            })
        }
    }
"""


def exercise():
    inject("ui/main.qml", OPEN)
    inject("ui/config/ConfigGeneral.qml", EDIT.replace("get(1)", "get(2)"))
    inject("ui/config/ConfigTransfer.qml", TRANSFER)
    inject("ui/config/ConfigDiagnostics.qml", DIAGNOSTICS)
    child = subprocess.Popen(["./dev.sh", "desktop", "--headless", "--mock"])
    log = LAB/"session.log"
    try:
        ready(child)
        for _ in range(95):
            if "PanelScope-report-ok" in log.read_text():
                break
            time.sleep(.1)
        assert "PanelScope-transfer-ok" in log.read_text() and "PanelScope-report-ok" in log.read_text()
        doc = json.loads((LAB/"control/widget.panelscope.json").read_text())
        assert doc["widget"] == "gpu" and doc["settings"]["primaryReading"] == 7
        (ROOT/"build").mkdir(exist_ok=True)
        shutil.copy2(LAB/"control/settings.png", ROOT/"build/config-transfer.png")
        shutil.copy2(LAB/"control/diagnostics.png", ROOT/"build/config-diagnostics.png")
        run("stop")
        cfg = (LAB/"profile/.config/plasma-org.kde.plasma.desktop-appletsrc").read_text()
        assert "primaryReading=7" in cfg and "refreshChoice=0" in cfg
        print("Native settings export, overwrite refusal, reset, import, Apply and diagnostics passed")
    finally:
        if child.poll() is None:
            run("stop", check=False)
        child.wait(timeout=12)
        if log.exists():
            for line in log.read_text().splitlines():
                if ".qml" in line or "Traceback" in line or "Error:" in line:
                    print(line)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="panelscope-transfer-") as tmp:
        for name in ("backend", "tools", "ui"):
            shutil.copytree(ROOT/name, Path(tmp)/name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("dev.sh", "stage.py"):
            shutil.copy2(ROOT/name, tmp)
        os.chdir(tmp)
        exercise()
