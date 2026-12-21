#!/usr/bin/python3
"""Build four standalone Plasma packages from the shared UI."""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "build/stage/plasma/plasmoids"
APPLETS = {
    "cpu": ("CPU", "CPU", "utilities-system-monitor"),
    "memory": ("Memory", "内存", "media-memory"),
    "network": ("Network", "网络", "network-wired"),
    "gpu": ("GPU", "GPU", "video-display"),
}


def prepare(dest=DEST):
    for key, (name, local_name, icon) in APPLETS.items():
        plugin = "org.panelscope." + key
        folder = dest / plugin
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(ROOT / "ui", folder / "contents/ui")
        metadata = {
            "KPackageStructure": "Plasma/Applet",
            "KPlugin": {
                "Id": plugin, "Name": "PanelScope " + name,
                "Name[zh_CN]": "PanelScope " + local_name,
                "Icon": icon, "Category": "System Information",
                "Version": "0.1.0-dev",
            },
            "X-Plasma-API-Minimum-Version": "6.0",
        }
        (folder / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")


if __name__ == "__main__":
    prepare()
