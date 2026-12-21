#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build four standalone Plasma packages from the shared UI."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from xml.etree import ElementTree as ET

from backend import __version__
from backend.profiles import COMMON, OPTIONS, defaults

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "build/stage/plasma/plasmoids"
APPLETS = {
    "cpu": ("CPU", "CPU", "utilities-system-monitor"),
    "memory": ("Memory", "内存", "memory"),
    "network": ("Network", "网络", "network-wired"),
    "gpu": ("GPU", "GPU", "video-display"),
}


PAGES = {
    "cpu": ("CPU", "utilities-system-monitor", "ConfigCpu"),
    "memory": ("Memory", "memory", "ConfigMemory"),
    "network": ("Network", "network-wired", "ConfigNetwork"),
    "gpu": ("GPU", "video-display", "ConfigGpu"),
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
    pages = [("General", "preferences-system", "ConfigGeneral")]
    if key in PAGES:
        pages.append(PAGES[key])
    pages.append(("Settings management", "document-import", "ConfigTransfer"))
    pages.append(("Diagnostics", "tools-report-bug", "ConfigDiagnostics"))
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
            if legacy and field == "readoutLayout":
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


def prepare(dest=DEST, installed=None):
    translations(dest.parent.parent)
    for key, (name, local_name, icon) in APPLETS.items():
        plugin = "org.panelscope." + key
        folder = dest / plugin
        legacy = "readoutLayout" in OPTIONS[key] and installed is not None and legacy_defaults(installed / plugin)
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(ROOT / "ui", folder / "contents/ui")
        write_config(folder, key, legacy)
        metadata = {
            "KPackageStructure": "Plasma/Applet",
            "KPlugin": {
                "Id": plugin, "Name": "PanelScope " + name,
                "Name[zh_CN]": "PanelScope " + local_name,
                "Icon": icon, "Category": "System Information",
                "Version": __version__,
            },
            "X-Plasma-API-Minimum-Version": "6.0",
        }
        (folder / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")


if __name__ == "__main__":
    prepare(installed=Path(sys.argv[1]) if len(sys.argv)>1 else None)
