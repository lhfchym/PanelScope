# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build a source distribution from one committed PanelScope tree."""

import argparse
import gzip
from hashlib import sha256
import io
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parents[1]
NOTES = ("RELEASE-NOTES.md", "RELEASE-NOTES.zh-CN.md")
SCRIPTS = ("dev.sh", "install.sh", "uninstall.sh")
LICENSE_COPY = "LICENSES/GPL-3.0-or-later.txt"


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def candidate(root):
    if Path(git(root, "rev-parse", "--show-toplevel").decode().strip()) != root:
        raise ValueError("Run the packager from a PanelScope checkout")
    commit = git(root, "rev-parse", "--verify", "HEAD").decode().strip()
    if git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Commit tracked changes before packaging")
    source = git(root, "show", commit + ":backend/__init__.py").decode()
    match = re.search(r'^__version__ = "(\d+\.\d+\.\d+(?:-rc\.[1-9]\d*)?)"$', source, re.M)
    if not match:
        raise ValueError("Expected a release or release candidate version")
    return commit, match[1]


def build(root, commit, version):
    name = f"PanelScope-{version}"
    prefix = name + "/"
    files = set(git(root, "ls-tree", "-r", "-z", "--name-only", commit).decode().split("\0")[:-1])
    if not {*SCRIPTS, *NOTES, "LICENSE", LICENSE_COPY, "REUSE.toml",
            "stage.py", "packaging/manage.py"} <= files:
        raise ValueError("Incomplete distribution tree")
    if git(root, "show", commit + ":LICENSE") != git(root, "show", commit + ":" + LICENSE_COPY):
        raise ValueError("The REUSE license text differs from LICENSE")
    data = git(root, "-c", "tar.umask=0022", "-c", "core.autocrlf=false",
               "archive", "--format=tar", "--prefix=" + prefix, commit)
    artifacts = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for item in archive:
            path = Path(item.name)
            if (not path.parts or path.parts[0] != name or ".." in path.parts
                    or {".git", "build", "__pycache__"}.intersection(path.parts)):
                raise ValueError(f"Unexpected archive path {item.name}")
            if item.isdir():
                continue
            relative = item.name.removeprefix(prefix)
            if not item.isfile() or relative not in files:
                raise ValueError(f"Unexpected archive entry {item.name}")
            files.remove(relative)
            if relative in SCRIPTS and not item.mode & 0o111:
                raise ValueError(f"Missing execute permission on {relative}")
            if relative in NOTES:
                notes = archive.extractfile(item).read()
                if not notes.startswith(f"# PanelScope {version}\n".encode()):
                    raise ValueError(f"Wrong version in {relative}")
                artifacts[relative] = notes
    if files:
        raise ValueError(f"Tracked files missing from archive: {sorted(files)}")
    compressed = io.BytesIO()
    with gzip.GzipFile(fileobj=compressed, mode="wb", mtime=0, compresslevel=9) as stream:
        stream.write(data)
    return {name + ".tar.gz": compressed.getvalue(), **artifacts}


def package(root=ROOT):
    commit, version = candidate(root)
    artifacts = build(root, commit, version)
    if artifacts != build(root, commit, version):
        raise ValueError("Two builds of the same commit produced different files")
    artifacts["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(artifacts.items())
    ).encode()
    output = root / "build" / "release" / version / commit
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        if (output.is_symlink() or {p.name for p in output.iterdir()} != set(artifacts)
                or any((output / name).is_symlink() or (output / name).read_bytes() != data
                       for name, data in artifacts.items())):
            raise ValueError(f"Existing release differs, please inspect {output}")
        return output

    # Keep partial output out of the release directory if a write fails.
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        for name, data in artifacts.items():
            (Path(tmp) / name).write_bytes(data)
        Path(tmp).rename(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(package())
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as error:
        parser.exit(1, f"Packaging failed: {error}\n")


if __name__ == "__main__":
    main()
