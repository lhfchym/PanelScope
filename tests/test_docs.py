# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

from backend import __version__


def documentation():
    for directory in (".", "artwork", "docs", "docs/screenshots"):
        yield from Path(directory).glob("*.md")


class DocumentationLinks(unittest.TestCase):
    def test_release_notes_match_the_package(self):
        commands = []
        for language in ("", ".zh-CN"):
            notes = Path(f"RELEASE-NOTES{language}.md").read_text()
            changes = Path(f"CHANGELOG{language}.md").read_text()
            self.assertEqual(notes.splitlines()[0], f"# PanelScope {__version__}")
            self.assertIn(f"## {__version__}\n", changes)
            commands.append(re.findall(r"```sh\n(.*?)```", notes, re.S))
            self.assertIn(f"tar -xzf PanelScope-{__version__}.tar.gz\n", commands[-1][0])
        self.assertEqual(*commands)

    def test_embedded_readmes_use_markdown_for_relative_links(self):
        # Forgejo rewrites Markdown links for branch and directory views, but
        # the browser resolves raw HTML hrefs against the slashless page URL.
        for page in documentation():
            if not page.name.startswith("README"):
                continue
            for href in re.findall(r"""<a\b[^>]*\bhref\s*=\s*["']([^"']+)""", page.read_text(), re.I):
                with self.subTest(page=page, href=href):
                    self.assertTrue(urlsplit(href).scheme or href.startswith("#"))

    def test_local_links_and_images(self):
        for page in documentation():
            for link in re.findall(r'(?:\]\(|src(?:set)?=")([^)"\s]+)', page.read_text()):
                url = urlsplit(link)
                if url.scheme:
                    continue
                with self.subTest(page=page, link=link):
                    target = page.parent / unquote(url.path) if url.path else page
                    self.assertTrue(target.is_file(), target)
                    if url.fragment:
                        titles = re.findall(r"^#+ (.+)$", target.read_text(), re.M)
                        anchors = {re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles}
                        self.assertIn(unquote(url.fragment), anchors)
