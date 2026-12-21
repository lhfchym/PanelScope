# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from stage import prepare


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
