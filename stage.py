#!/usr/bin/python3
"""Build four standalone Plasma packages from the shared UI."""
from pathlib import Path
import json
import shutil
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "build/stage/plasma/plasmoids"
APPLETS = {
    "cpu": ("CPU", "CPU", "utilities-system-monitor"),
    "memory": ("Memory", "内存", "memory"),
    "network": ("Network", "网络", "network-wired"),
    "gpu": ("GPU", "GPU", "video-display"),
}


COMMON = dict(refreshChoice=1, historyChoice=2, rankChoice=0,
              mergeProcesses=True, freezeRanking=True, middleClick=0)
OPTIONS = {
    "cpu": dict(systemStyle=0, showTemperature=False, cpuBasis=0),
    "memory": dict(systemStyle=0, memoryUnit=0),
    "network": dict(interfaceName="", includeVirtual=False, rateUnit=0, digits=1,
                    uploadFirst=False, twoRows=False, defaultPeriod=0),
    "gpu": dict(gpuDevice="", gpuStyle=0, gpuReadout=True, gpuPercent=False,
                coreColor="#4464ac", vramColor="#89501d", showEngines=True),
}
PAGES = {
    "cpu": ("CPU", "utilities-system-monitor", "ConfigCpu"),
    "memory": ("内存", "memory", "ConfigMemory"),
    "network": ("网络", "network-wired", "ConfigNetwork"),
    "gpu": ("显卡", "video-display", "ConfigGpu"),
}


def write_config(folder, key):
    """Build one native KConfig schema per applet from its own settings."""
    dest = folder / "contents/config"
    dest.mkdir()
    root = ET.Element("kcfg", xmlns="http://www.kde.org/standards/kcfg/1.0")
    ET.SubElement(root, "kcfgfile", name="")
    group = ET.SubElement(root, "group", name="General")
    types = {bool: "Bool", int: "Int", str: "String"}
    options = {**COMMON, **OPTIONS.get(key, {})}
    for name, default in options.items():
        entry = ET.SubElement(group, "entry", name=name, type=types[type(default)])
        ET.SubElement(entry, "default").text = str(default).lower() if type(default) is bool else str(default)
    ET.indent(root)
    ET.ElementTree(root).write(dest / "main.xml", encoding="utf-8", xml_declaration=True)
    pages = [("常规", "preferences-system", "ConfigGeneral")]
    if key in PAGES:
        pages.append(PAGES[key])
    model = ["import QtQuick", "import org.kde.plasma.configuration", "", "ConfigModel {"]
    for title, icon, file in pages:
        # Plasma supplies every setting and its default to each category.
        # Keep the editable aliases in QML and supply passthrough keys here.
        own = COMMON if file == "ConfigGeneral" else OPTIONS[key]
        wrapper = [f"{file} {{"]
        for field in options:
            wrapper.append(f"    property var cfg_{field}Default")
            if field not in own:
                wrapper.append(f"    property var cfg_{field}")
        wrapper.append("    function restoreDefaults() {")
        for field in own:
            wrapper.append(f"        cfg_{field} = cfg_{field}Default")
        wrapper.extend(["    }", "}", ""])
        page = folder / "contents/ui/config" / f"{file}Page.qml"
        page.write_text("\n".join(wrapper), encoding="utf-8")
        model.append(f'    ConfigCategory {{ name: "{title}"; icon: "{icon}"; source: "config/{page.name}" }}')
    (dest / "config.qml").write_text("\n".join(model + ["}", ""]), encoding="utf-8")


def prepare(dest=DEST):
    for key, (name, local_name, icon) in APPLETS.items():
        plugin = "org.panelscope." + key
        folder = dest / plugin
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(ROOT / "ui", folder / "contents/ui")
        write_config(folder, key)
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
