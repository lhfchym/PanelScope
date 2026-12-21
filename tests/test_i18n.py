# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

import gettext
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from stage import APPLETS, translations


class Catalog(unittest.TestCase):
    def test_chinese_coverage_and_placeholder_parity(self):
        with TemporaryDirectory() as tmp:
            translations(Path(tmp))
            tr = gettext.translation("panelscope", Path(tmp)/"locale", ["zh_CN"])
        messages = {"General", *(applet.name for applet in APPLETS.values())}
        for path in [*Path("ui").rglob("*.qml"), Path("ui/Readouts.js"), Path("tools/Preview.qml")]:
            for literal in re.findall(r'i18n\(("(?:[^"\\]|\\.)*")', path.read_text()):
                messages.add(json.loads(literal))
        self.assertGreater(len(messages), 120)
        for key in messages - {"CPU"}:
            with self.subTest(key=key):
                value = tr.gettext(key)
                self.assertNotEqual(value, key)
                self.assertEqual(sorted(re.findall(r"%\d", key)), sorted(re.findall(r"%\d", value)))
