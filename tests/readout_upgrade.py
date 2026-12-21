# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Check legacy defaults and saved choices in an isolated Plasma profile."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from desktop_smoke import ready, run


def verify():
    lab = Path("build/desktop")
    profile = lab/"profile"
    for key in ("cpu", "memory", "gpu"):
        config = profile/".local/share/plasma/plasmoids"/("org.panelscope."+key)/"contents/config"
        config.mkdir(parents=True)
        if key == "cpu":
            (config.parents[1]/".panelscope").touch()
            continue
        entry = ('<entry name="gpuReadout" type="Bool"><default>true</default>' if key == "gpu"
                 else '<entry name="systemStyle" type="Int"><default>0</default>')
        (config/"main.xml").write_text(f'<kcfg><group name="General">{entry}</entry></group></kcfg>')
    layout = profile/".config/plasma-org.kde.plasma.desktop-appletsrc"
    layout.parent.mkdir(parents=True)
    with layout.open("w") as fp:
        print("[Containments][1]\nformfactor=2\nlastScreen=0\nlocation=3\nplugin=org.kde.panel",file=fp)
        print("\n[Containments][1][General]\nAppletOrder=2;3;4;5;6;7",file=fp)
        for index, (key, values) in enumerate((
            ("cpu", ""), ("memory", "systemStyle=2"),
            ("cpu", "systemStyle=1\nshowTemperature=true"),
            ("memory", "systemStyle=1\nmemoryUnit=1"),
            ("gpu", "gpuReadout=false"), ("gpu", "gpuPercent=true"),
        ), 2):
            group = f"[Containments][1][Applets][{index}]"
            print(f"\n{group}\nplugin=org.panelscope.{key}\n\n{group}[Configuration][General]\n{values}", file=fp)
    child = subprocess.Popen(["./dev.sh", "desktop", "--headless", "--mock"])
    try:
        first = ready(child)
        for status in (first, json.loads(run("reload").stdout)):
            widths = [w["width"] for w in status["panels"][0]["widgets"]]
            assert widths == [30, 16, 98, 110, 48, 88], widths
        saved = layout.read_text()
        for key in ("readoutLayout=0", "readoutLayout=1", "readoutLayout=3", "primaryReading=1"):
            assert key in saved, key
        gpu = saved.split("[Containments][1][Applets][7][Configuration][General]")[1].split("\n[")[0]
        assert "secondaryReading=1" in gpu and "readoutLayout=3" in gpu, gpu
        print("Legacy system layouts, hidden GPU readings and VRAM percentage survived reload")
    finally:
        if child.poll() is None:
            run("stop", check=False)
        child.wait(timeout=12)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="panelscope-upgrade-") as tmp:
        for name in ("backend", "tools", "ui"):
            shutil.copytree(root/name, Path(tmp)/name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("dev.sh", "stage.py"):
            shutil.copy2(root/name, tmp)
        os.chdir(tmp)
        verify()
