# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify vertical form factor and thickness on a disposable Plasma panel."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from desktop_smoke import ready, run


def verify():
    config = Path("build/desktop/profile/.config")
    config.mkdir(parents=True)
    (config/"plasmashellrc").write_text(
        "[PlasmaViews][Panel 1]\nfloating=0\n\n[PlasmaViews][Panel 1][Defaults]\nthickness=38\n")
    with (config/"plasma-org.kde.plasma.desktop-appletsrc").open("w") as fp:
        print("[Containments][1]\nformfactor=3\nlastScreen=0\nlocation=5\nplugin=org.kde.panel", file=fp)
        print("\n[Containments][1][General]\nAppletOrder=2;3;4;5", file=fp)
        for i, widget in enumerate(("gpu", "cpu", "memory", "network"), 2):
            print(f"\n[Containments][1][Applets][{i}]\nplugin=org.panelscope.{widget}", file=fp)
    child = subprocess.Popen(["./dev.sh", "desktop", "--headless", "--mock"])
    try:
        panel, = ready(child)["panels"]
        assert panel["edge"] == "left", panel
        assert [w["height"] for w in panel["widgets"]] == [62, 62, 62, 96], panel
        assert all(0 < w["width"] <= 38 for w in panel["widgets"]), panel
        log = Path("build/desktop/session.log").read_text()
        assert not any(e in log for e in ("Binding loop", "ReferenceError", "TypeError", "Unable to assign"))
        print("Vertical panel dimensions passed")
    finally:
        if child.poll() is None:
            run("stop", check=False)
        child.wait(timeout=12)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="panelscope-panel-") as tmp:
        for name in ("backend", "tools", "ui"):
            shutil.copytree(root/name, Path(tmp)/name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("dev.sh", "stage.py"):
            shutil.copy2(root/name, tmp)
        os.chdir(tmp)
        verify()
