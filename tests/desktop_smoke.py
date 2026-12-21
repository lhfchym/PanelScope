# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""End-to-end checks for a disposable, headless PanelScope desktop."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time


def run(*args, check=True):
    return subprocess.run(["./dev.sh", *args], check=check, timeout=40,
                          capture_output=True, text=True)


def ready(process):
    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError("Test desktop exited during startup")
        if Path("build/desktop/control/socket").is_socket():
            return json.loads(run("status").stdout)
        time.sleep(.25)
    raise RuntimeError("Timed out waiting for desktop")


def verify(data):
    assert data["pid_namespace"] != os.readlink("/proc/self/ns/pid")
    assert data["headless"] and data["mode"] == "mock"
    assert data["desktops"] == 1 and data["wallpaper"] == "org.panelscope.test"
    panel, = data["panels"]
    assert panel["edge"] == "top"
    widgets = panel["widgets"]
    assert [w["type"].split(".")[-1] for w in widgets] == ["gpu", "cpu", "memory", "network"]
    assert [w["width"] for w in widgets] == [88, 58, 58, 288]
    assert all(w["height"] > 0 for w in widgets)


def exercise():
    lab = Path("build/desktop")
    config = lab / "profile/.config/plasmashellrc"
    # Confirm each applet actually receives periodic data, beyond having geometry.
    feed = Path("ui/Feed.qml")
    feed.write_text(feed.read_text().replace(
        "snapshot = JSON.parse(reply.value)",
        'snapshot = JSON.parse(reply.value)\n            console.info("PanelScope-feed", poll.mode)'))
    for cycle in (1, 2):
        child = subprocess.Popen(["./dev.sh", "desktop", "--headless", "--mock-gpu", "intel"])
        try:
            first = ready(child)
            verify(first)
            assert "Intel" in first["gpu"]
            assert run("desktop", "--headless", check=False).returncode != 0
            if cycle == 1:
                feed.write_text(feed.read_text().replace("PanelScope-feed", "New-feed"))
                second = json.loads(run("reload").stdout)
                verify(second)
                assert second["pid_namespace"] == first["pid_namespace"]
                assert second["shell_pid"] != first["shell_pid"]
                assert second["generation"] == 2
                time.sleep(2.2)
                log = (lab / "session.log").read_text()
                assert log.count("New-feed gpuSummary") >= 2
                for mode in ("compact", "cpuSummary", "ramSummary"):
                    assert log.count("New-feed "+mode) >= 2
                errors = [line for line in log.splitlines() if re.search(
                    "error when loading applet|ReferenceError|TypeError|"
                    "Binding loop|Unable to assign|is not installed", line)]
                assert not errors, errors
                run("stop")
            else:
                assert first["panels"][0]["height"] == 44
                run("reset")
            assert child.wait(timeout=8) == 0
        except Exception:
            if (lab / "session.log").exists():
                print((lab / "session.log").read_text()[-2400:])
            raise
        finally:
            if child.poll() is None:
                run("stop", check=False)
                if child.poll() is None:
                    child.terminate()
                child.wait(timeout=10)
        assert not (lab / "control/socket").exists()
        if cycle == 1:
            config.write_text(config.read_text().replace("thickness=38", "thickness=44"))
        else:
            assert not config.exists()
            assert len(list(lab.glob("previous-*/.config/plasmashellrc"))) == 1
    print("Private desktop, data polling, reload, persistence, stop and reset passed")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="panelscope-test-") as tmp:
        for name in ("backend", "tools", "ui"):
            shutil.copytree(root / name, Path(tmp) / name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("dev.sh", "stage.py"):
            shutil.copy2(root / name, tmp)
        os.chdir(tmp)
        exercise()
