# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import release


@unittest.skipUnless(shutil.which("git"), "Git is required to build source packages")
class SourcePackage(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        release.git(self.root, "init", "--quiet", "--template=")
        for name in (*release.SCRIPTS, *release.NOTES, "LICENSE", release.LICENSE_COPY,
                     "REUSE.toml", "stage.py", "packaging/manage.py", "backend/__init__.py"):
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(release.ROOT / name, dest)
            if name in release.SCRIPTS:
                dest.chmod(0o755)
        self.commit()

    def commit(self):
        release.git(self.root, "add", ".")
        release.git(self.root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                    "commit", "-qm", "Fixture")

    def test_local_exports_are_ignored_without_hiding_project_files(self):
        shutil.copyfile(release.ROOT / ".gitignore", self.root / ".gitignore")
        private = {
            "build/custom-name.json", "local.png", "backup.zip", "PanelScope-main.bundle",
            "samples/gpu-1.json", "gpu.json", "diagnostics.json", "run/diagnostics-1.json",
            "run/panelscope-diagnostics-123.json", "run/cpu.panelscope.json",
            "state/traffic.json", "state/traffic.tmp", "state/traffic.invalid-123.json",
            "run/.panelscope-abc", "run/preview.png", "run/screenshot-1.png",
            "run/session.log", "run/.env", ".env.local", "keys/id_ed25519", "keys/test.pem",
        }
        public = {
            ".env.example", "docs/screenshots/en/preview.png", "docs/screenshots/zh-CN/gpu.png",
            "artwork/icon.png", "packaging/legacy_files.json", "tools/wallpaper/metadata.json",
            "tests/fixtures/devices.json", "tools/gpu_trace.py",
        }
        # Exercise a normal bulk add in a disposable repository, independent of user excludes.
        for name in private | public:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        release.git(self.root, "-c", "core.excludesFile=/dev/null", "add", ".")
        staged = release.git(self.root, "diff", "--cached", "--name-only").decode().splitlines()
        self.assertEqual(set(staged), public | {".gitignore"})

    def test_only_committed_sources_and_matching_notes(self):
        (self.root / "build").mkdir()
        (self.root / "build/diagnostics.json").touch()
        (self.root / "local.png").touch()
        commit, version = release.candidate(self.root)
        output = release.package(self.root)
        self.assertEqual(output.name, commit)
        name = f"PanelScope-{version}"
        with tarfile.open(output / (name + ".tar.gz")) as archive:
            self.assertEqual(archive.pax_headers["comment"], commit)
            paths = {item.name for item in archive if item.isfile()}
            tracked = release.git(self.root, "ls-files").decode().splitlines()
            self.assertEqual(paths, {f"{name}/{path}" for path in tracked})
            for path in release.SCRIPTS:
                self.assertEqual(archive.getmember(f"{name}/{path}").mode, 0o755)
            for path in release.NOTES:
                self.assertEqual(archive.extractfile(f"{name}/{path}").read(), (output / path).read_bytes())

    def test_refuses_dirty_or_invalid_sources(self):
        script = self.root / "install.sh"
        script.write_text("changed")
        with self.assertRaisesRegex(ValueError, "tracked changes"):
            release.package(self.root)
        script.chmod(0o644)
        self.commit()
        with self.assertRaisesRegex(ValueError, "execute permission"):
            release.package(self.root)

    def test_missing_or_inconsistent_licensing_metadata(self):
        copy = self.root / release.LICENSE_COPY
        copy.write_text("different license")
        self.commit()
        with self.assertRaisesRegex(ValueError, "differs from LICENSE"):
            release.package(self.root)
        shutil.copyfile(self.root / "LICENSE", copy)
        (self.root / "REUSE.toml").unlink()
        self.commit()
        with self.assertRaisesRegex(ValueError, "Incomplete distribution"):
            release.package(self.root)

    def test_rebuild_and_verify_all_downloads(self):
        output = release.package(self.root)
        self.assertEqual(release.package(self.root), output)
        checksums = (output / "SHA256SUMS").read_text().splitlines()
        names = {line.split("  ")[1] for line in checksums}
        self.assertEqual(names, {*release.NOTES, f"PanelScope-{output.parent.name}.tar.gz"})
        verify = ["sha256sum", "--strict", "--check", "SHA256SUMS"]
        subprocess.run(verify, cwd=output, capture_output=True, check=True)
        for name in names:
            with self.subTest(name=name):
                path = output / name
                original = path.read_bytes()
                path.write_bytes(b"changed")
                self.assertNotEqual(subprocess.run(verify, cwd=output, capture_output=True).returncode, 0)
                with self.assertRaisesRegex(ValueError, "Existing release differs"):
                    release.package(self.root)
                self.assertEqual(path.read_bytes(), b"changed")
                path.write_bytes(original)

    def test_inconsistent_builds_do_not_create_a_release(self):
        with patch.object(release, "build", side_effect=[{"file": b"a"}, {"file": b"b"}]):
            with self.assertRaisesRegex(ValueError, "different files"):
                release.package(self.root)
        self.assertFalse((self.root / "build/release").exists())

    def test_rejects_mismatched_notes_and_links(self):
        notes = self.root / release.NOTES[0]
        notes.write_text("older version")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Wrong version"):
            release.package(self.root)
        notes.unlink()
        notes.symlink_to("LICENSE")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Unexpected archive entry"):
            release.package(self.root)
