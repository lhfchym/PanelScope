# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify vertical form factor and thickness on a disposable Plasma panel."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from desktop_smoke import ready, run


def verify():
    # Exercise the real applet's availableScreenRect binding in the guest.
    # A standalone ResourcePopup cannot check the Plasma property owner.
    main = Path("ui/main.qml")
    main.write_text(main.read_text().rstrip()[:-1] + """
    Timer {
        interval: 400
        running: root.metric === "cpu"
        repeat: true
        onTriggered: {
            root.expanded = true
            const popup = root.fullRepresentationItem
            if (!popup || !popup.cores.length) return
            popup.extra = true
            if (popup.availableHeight > 0 && popup.availableHeight === root.availableScreenRect.height
                    && popup.height > 0 && popup.height <= popup.availableHeight) {
                console.info("PanelScope-popup-bounded")
                stop()
            }
        }
    }
}
""")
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
        for _ in range(50):
            log = Path("build/desktop/session.log").read_text()
            if "PanelScope-popup-bounded" in log:
                break
            time.sleep(.1)
        assert "PanelScope-popup-bounded" in log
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
