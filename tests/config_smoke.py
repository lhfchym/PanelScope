"""Exercise Plasma's real configuration dialog in a disposable Bubblewrap session."""
import json
import os
from pathlib import Path
import shutil
import subprocess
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
            dialog.grabToImage(result => result.saveToFile("/control/general.png"))
            if (page.cfg_refreshChoice !== 1) throw new Error("Unexpected default")
            page.cfg_refreshChoice = 0
            page.restoreDefaults()
            if (page.cfg_refreshChoice !== 1) throw new Error("Reset failed")
            page.cfg_refreshChoice = 0
            page.cfg_rankChoice = 2
            page.cfg_mergeProcesses = false
            if (!dialog.isConfigurationChanged()) throw new Error("Settings not dirty")
            dialog.saveConfig()
            console.info("PanelScope-config-applied")
        }
    }
"""


def inject(name, code):
    path = Path(name)
    original = path.read_text()
    path.write_text(original.rstrip()[:-1]+code+"}\n")
    return original


def exercise():
    original = inject("ui/main.qml", OPEN)
    inject("ui/config/ConfigGeneral.qml", EDIT)
    child = subprocess.Popen(["./dev.sh", "desktop", "--headless", "--mock"])
    log = LAB/"session.log"
    try:
        ready(child)
        for _ in range(70):
            if "PanelScope-config-applied" in log.read_text():
                break
            time.sleep(.1)
        time.sleep(.5)
        assert "PanelScope-config-applied" in log.read_text()
        Path("ui/main.qml").write_text(original)
        status = json.loads(run("reload").stdout)
        assert status["generation"] == 2
        cfg = (LAB/"profile/.config/plasma-org.kde.plasma.desktop-appletsrc").read_text()
        for entry in ("rankChoice=2", "refreshChoice=0", "mergeProcesses=false"):
            assert cfg.count(entry) == 1, entry
        print("Native configuration and persistence passed")
    finally:
        if child.poll() is None:
            run("stop", check=False)
        child.wait(timeout=12)
        if log.exists():
            for line in log.read_text().splitlines():
                if any(x in line for x in ("qml:", ".qml", "KConfig")) and "portal" not in line:
                    print(line)
        for image in (LAB/"control").glob("*.png"):
            (ROOT/"build").mkdir(exist_ok=True)
            shutil.copy2(image, ROOT/"build"/("config-"+image.name))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="panelscope-config-") as tmp:
        for name in ("backend", "tools", "ui"):
            shutil.copytree(ROOT/name, Path(tmp)/name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("dev.sh", "stage.py"):
            shutil.copy2(ROOT/name, tmp)
        os.chdir(tmp)
        exercise()
