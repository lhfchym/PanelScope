#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build four standalone Plasma packages from the shared UI."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from typing import NamedTuple
from xml.etree import ElementTree as ET

from backend import __license__, __version__
from backend.profiles import COMMON, OPTIONS, defaults

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "build/stage/plasma/plasmoids"


class Applet(NamedTuple):
    name: str
    name_zh: str
    icon: str
    page: str
    description: str
    description_zh: str


APPLETS = {
    "cpu": Applet("CPU", "CPU", "utilities-system-monitor", "ConfigCpu",
                  "Monitor CPU load, individual cores and the busiest processes",
                  "查看 CPU 总负载、各核心使用率和进程排行"),
    "memory": Applet("Memory", "内存", "memory", "ConfigMemory",
                     "Track used and available memory and see which processes use the most",
                     "查看已用和可用内存，以及占用内存最多的进程"),
    "network": Applet("Network", "网络", "network-wired", "ConfigNetwork",
                      "Track upload and download speeds, link speed and traffic totals",
                      "查看上传和下载速度、网卡协商速率和累计流量"),
    "gpu": Applet("GPU", "GPU", "video-display", "ConfigGpu",
                  "Track GPU load, video memory and activity by engine and process",
                  "查看 GPU 核心负载、显存使用量及各引擎和进程的占用情况"),
}


def legacy_defaults(folder):
    """Keep old implicit rings and distinguish pre-layout settings on upgrades."""
    schema = folder / "contents/config/main.xml"
    if not schema.is_file():
        # The original managed widgets predate the configuration schema.
        # A new installation has neither a marker nor a schema.
        return (folder/".panelscope").is_file()
    layout = ET.parse(schema).find(".//{*}entry[@name='readoutLayout']/{*}default")
    return layout is None or layout.text == "-1"


def write_config(folder, key, legacy=False):
    """Build one native KConfig schema per applet from its own settings."""
    dest = folder / "contents/config"
    dest.mkdir()
    root = ET.Element("kcfg", xmlns="http://www.kde.org/standards/kcfg/1.0")
    ET.SubElement(root, "kcfgfile", name="")
    group = ET.SubElement(root, "group", name="General")
    types = {bool: "Bool", int: "Int", str: "String"}
    options = {**COMMON, **OPTIONS.get(key, {})}
    if legacy:
        options["readoutLayout"] = -1
        if key in ("cpu", "memory"):
            # Old installations did not persist the default ring in the panel config.
            options["systemStyle"] = 0
    for name, default in options.items():
        entry = ET.SubElement(group, "entry", name=name, type=types[type(default)])
        ET.SubElement(entry, "default").text = str(default).lower() if type(default) is bool else str(default)
    ET.indent(root)
    ET.ElementTree(root).write(dest / "main.xml", encoding="utf-8", xml_declaration=True)
    applet = APPLETS[key]
    pages = [("General", "preferences-system", "ConfigGeneral"),
             (applet.name, applet.icon, applet.page),
             ("Settings management", "document-import", "ConfigTransfer"),
             ("Diagnostics", "tools-report-bug", "ConfigDiagnostics")]
    model = ["import QtQuick", "import org.kde.plasma.configuration", "", "ConfigModel {"]
    for title, icon, file in pages:
        # Plasma supplies every setting and its default to each category.
        # Keep the editable aliases in QML and supply passthrough keys here.
        own = COMMON if file == "ConfigGeneral" else OPTIONS[key]
        wrapper = [f"{file} {{"]
        if file == "ConfigDiagnostics":
            own = {}
        if file == "ConfigTransfer":
            own = {}
            wrapper += [f'    widget: "{key}"', '    defaults: (' + json.dumps(defaults(key)) + ')']
        for field in options:
            wrapper.append(f"    property var cfg_{field}Default")
            if field not in own:
                wrapper.append(f"    property var cfg_{field}")
        wrapper.append("    function restoreDefaults() {")
        for field in own:
            default = f"cfg_{field}Default"
            # Migration-only defaults preserve existing implicit choices.
            # Explicit resets always use the same values as Restore all.
            if legacy and field in ("readoutLayout", "systemStyle"):
                default = str(OPTIONS[key][field])
            wrapper.append(f"        cfg_{field} = {default}")
        wrapper.extend(["    }", "}", ""])
        page = folder / "contents/ui/config" / f"{file}Page.qml"
        page.write_text("\n".join(wrapper), encoding="utf-8")
        model.append(f'    ConfigCategory {{ name: i18nd("panelscope", "{title}"); icon: "{icon}"; source: "config/{page.name}" }}')
    (dest / "config.qml").write_text("\n".join(model + ["}", ""]), encoding="utf-8")


def translations(data_root):
    target = data_root / "locale/zh_CN/LC_MESSAGES/panelscope.mo"
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["msgfmt", "-o", target, ROOT/"ui/i18n/zh_CN.po"], check=True)


def write_metadata(folder, metadata):
    """Apply the same release information to every generated Plasma package."""
    metadata["KPlugin"].update({
        "Version": __version__,
        "License": __license__,
        "Authors": [{"Name": "PanelScope contributors", "Name[zh_CN]": "PanelScope 贡献者"}],
        "Copyright": "© 2026 PanelScope contributors",
    })
    (folder / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")


def prepare(dest=DEST, installed=None):
    translations(dest.parent.parent)
    for key, applet in APPLETS.items():
        plugin = "org.panelscope." + key
        folder = dest / plugin
        legacy = "readoutLayout" in OPTIONS[key] and installed is not None and legacy_defaults(installed / plugin)
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(ROOT / "ui", folder / "contents/ui")
        write_config(folder, key, legacy)
        write_metadata(folder, {
            "KPackageStructure": "Plasma/Applet",
            "KPlugin": {
                "Id": plugin, "Name": "PanelScope " + applet.name,
                "Name[zh_CN]": "PanelScope " + applet.name_zh,
                "Description": applet.description,
                "Description[zh_CN]": applet.description_zh,
                "Icon": applet.icon, "Category": "System Information",
            },
            "X-Plasma-API-Minimum-Version": "6.0",
        })


if __name__ == "__main__":
    prepare(installed=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None)
