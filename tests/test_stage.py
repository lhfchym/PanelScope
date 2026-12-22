# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from backend import __version__
from stage import APPLETS, prepare


class ReleaseMetadata(unittest.TestCase):
    def test_version_command(self):
        version = subprocess.check_output(["./dev.sh", "--version"], text=True)
        self.assertEqual(version.strip(), "PanelScope " + __version__)

    def test_four_localized_applets(self):
        with TemporaryDirectory() as folder:
            dest = Path(folder)/"data/plasma/plasmoids"
            prepare(dest)
            expected = {"org.panelscope." + key for key in ("cpu", "memory", "network", "gpu")}
            self.assertEqual({p.name for p in dest.iterdir()}, expected)
            for plugin in expected:
                with self.subTest(plugin=plugin):
                    data = json.loads((dest/plugin/"metadata.json").read_text())
                    self.assertEqual(data["KPackageStructure"], "Plasma/Applet")
                    self.assertEqual(data["X-Plasma-API-Minimum-Version"], "6.0")
                    info = data["KPlugin"]
                    self.assertEqual(info["Id"], plugin)
                    self.assertEqual(info["Version"], __version__)
                    self.assertEqual(info["License"], "GPL-3.0-or-later")
                    self.assertTrue(info["Authors"][0]["Name"])
                    self.assertTrue(info["Copyright"])
                    self.assertTrue(info["Icon"])
                    for suffix in ("", "[zh_CN]"):
                        self.assertTrue(info["Name" + suffix].startswith("PanelScope "))
                        self.assertTrue(info["Description" + suffix])
                    self.assertNotEqual(info["Description"], info["Description[zh_CN]"])


class Upgrade(unittest.TestCase):
    def test_pre_schema_rings_and_fresh_bars(self):
        with TemporaryDirectory() as folder:
            installed = Path(folder)/"old"
            dest = Path(folder)/"data/plasma/plasmoids"
            plugins = ["org.panelscope.cpu", "org.panelscope.memory"]
            for plugin in plugins:
                (installed/plugin).mkdir(parents=True)
            for legacy in (False, True):
                if legacy:
                    for plugin in plugins:
                        (installed/plugin/".panelscope").touch()
                prepare(dest, installed)
                # Rebuilding after the first upgrade must keep implicit choices.
                prepare(dest, dest)
                for plugin in plugins:
                    xml = ET.parse(dest/plugin/"contents/config/main.xml")
                    values = {entry.get("name"): entry.findtext("{*}default")
                              for entry in xml.findall(".//{*}entry")}
                    self.assertEqual(values["systemStyle"], "0" if legacy else "2")
                    self.assertEqual(values["readoutLayout"], "-1" if legacy else "2")
                    if legacy:
                        config = dest/plugin/"contents/ui/config"
                        page = APPLETS[plugin.split(".")[-1]].page
                        reset = (config/(page+"Page.qml")).read_text()
                        transfer = (config/"ConfigTransferPage.qml").read_text()
                        defaults = json.loads(transfer.split("defaults: (")[1].split(")\n")[0])
                        for field in ("systemStyle", "readoutLayout"):
                            self.assertIn(f"cfg_{field} = {defaults[field]}\n", reset)
