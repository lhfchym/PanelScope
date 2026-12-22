# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Own only files installed by PanelScope, including across XDG root changes."""
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile


def installation_root(path):
    # Resolve parent components in the user-supplied root only. Never follow
    # symlinks in the managed part of a file path to establish ownership.
    return path.resolve() if path.is_absolute() else path


ROOT = Path(__file__).resolve().parents[1]
HOME = installation_root(Path.home())
LIB = HOME/".local/lib/panelscope"
MARKER = LIB/".panelscope"
DATA = installation_root(Path(os.getenv("XDG_DATA_HOME") or HOME/".local/share"))
CONFIG = installation_root(Path(os.getenv("XDG_CONFIG_HOME") or HOME/".config"))
UNIT = CONFIG/"systemd/user/panelscope.service"
CATALOG = DATA/"locale/zh_CN/LC_MESSAGES/panelscope.mo"
APPLETS = [DATA/"plasma/plasmoids"/("org.panelscope."+key)
           for key in ("cpu", "memory", "network", "gpu")]
STAGE = ROOT/"build/stage"

def require(condition, path):
    if not condition:
        raise SystemExit(f"Refusing unmanaged, modified or relocated installation: {path}")


def digest(path):
    require(not path.is_symlink() and path.is_file(), path)
    return sha256(path.read_bytes()).hexdigest()


def targets():
    files = {UNIT: ROOT/"packaging/panelscope.service", CATALOG: STAGE/CATALOG.relative_to(DATA),
             LIB/"monitor.py": ROOT/"monitor.py", LIB/"LICENSE": ROOT/"LICENSE"}
    for src in (ROOT/"backend").rglob("*.py"):
        files[LIB/src.relative_to(ROOT)] = src
    for applet in APPLETS:
        folder = STAGE/applet.relative_to(DATA)
        for src in folder.rglob("*"):
            if src.is_file():
                files[applet/src.relative_to(folder)] = src
        files[applet/".panelscope"] = None
    return files


def roots():
    return [str(p.resolve()) for p in (LIB, UNIT.parent, CATALOG.parent, APPLETS[0].parent)]


def safe_parents(path):
    for folder in [LIB, *APPLETS]:
        if folder in path.parents:
            for parent in path.parents:
                if parent == folder:
                    break
                require(not parent.is_symlink(), parent)


def legacy_inventory(install, repair=False):
    # Empty markers predate per-install inventories. Only adopt recognized
    # files, never infer ownership from the contents of a user's directory.
    # Digests are from the open-source history d9de1bb..748bf85 inclusive,
    # including both fresh and upgrade output of each version of stage.py.
    known = json.loads((ROOT/"packaging/legacy_files.json").read_text())
    sources = targets()
    owned = {}

    def adopt(path, hashes):
        safe_parents(path)
        if not path.exists() and not path.is_symlink():
            return
        actual = digest(path)
        source = sources.get(path)
        require(actual in hashes or (source and source.is_file() and actual == digest(source)), path)
        owned[path] = actual

    # Legacy markers have no record of the original XDG roots. A matching
    # file in a different directory alone does not establish ownership.
    check_unit(allow_missing=True)
    if UNIT.exists():
        enabled = UNIT.parent/"graphical-session.target.wants"/UNIT.name
        require(enabled.is_symlink() and enabled.resolve() == UNIT.resolve(), enabled)
    else:
        # Only repair an early, pre-unit interruption with no installed
        # widgets. Never uninstall the shared backend from an empty XDG root.
        require(install and not any(p.exists() for p in APPLETS), UNIT)
    adopt(UNIT, [digest(ROOT/"packaging/panelscope.service")])
    adopt(CATALOG, known["catalog"])
    for folder in APPLETS:
        if folder.exists():
            marker = folder/".panelscope"
            require(marker.is_file(), marker)
            adopt(marker, [sha256(b"").hexdigest()])
    if not any(folder/".panelscope" in owned for folder in APPLETS) and (
            not install or ((LIB/"monitor.py").exists() and not repair)):
        raise SystemExit("Cannot verify legacy widgets. Use the original XDG_DATA_HOME "
                         "and XDG_CONFIG_HOME. Only for an interrupted legacy installation "
                         "there, run ./install.sh --repair-legacy.")
    for key, hashes in known.items():
        if key.startswith("lib/"):
            adopt(LIB/key[4:], hashes)
        elif key.startswith("applet/"):
            for folder in APPLETS:
                adopt(folder/key[7:], hashes)
    return owned


def recorded_files(entries):
    files = {}
    for key, value in entries.items():
        path = Path(key)
        if path not in (UNIT, CATALOG) and not any(p in path.parents for p in [LIB, *APPLETS]):
            # Older manifests stored the raw XDG prefix despite recording
            # canonical roots. Only rebase a prefix matching the original root.
            require(path.is_absolute(), path)
            for parent in path.parents:
                suffix = path.relative_to(parent)
                if ".." in suffix.parts:
                    break
                if suffix.parts[0] not in ("plasma", "locale", "systemd", ".local"):
                    continue
                root = {"systemd": CONFIG, ".local": HOME}.get(suffix.parts[0], DATA)
                if parent.resolve() == root.resolve():
                    path = root/suffix
                    break
        require(path not in files, path)
        files[path] = value
    return files


def inventory(install, repair=False):
    require(all(p.is_absolute() for p in (LIB, CONFIG, DATA)), "XDG paths")
    for p in [LIB, *APPLETS, MARKER, UNIT, CATALOG]:
        require(not p.is_symlink(), p)
    if not MARKER.is_file():
        require(install and not LIB.exists(), LIB)
        for p in [*APPLETS, UNIT, CATALOG]:
            require(not p.exists(), p)
        return {}
    pending = {}
    raw = MARKER.read_text()
    if raw:
        record = json.loads(raw)
        require(record["roots"] == roots(), "use the original installation directories")
        owned = recorded_files(record["files"])
        pending = recorded_files(record.get("pending", {}))
        if record.get("removing") is True and not UNIT.exists():
            # A retry after removing the unit must never disable a replacement.
            owned.pop(UNIT, None)
    else:
        owned = legacy_inventory(install, repair)
    for path in owned.keys() | pending.keys():
        require(".." not in path.parts and path != MARKER and
                (path in (UNIT, CATALOG) or any(folder in path.parents for folder in [LIB, *APPLETS])), path)
        safe_parents(path)
        require(not path.is_symlink(), path)
        if path.exists():
            actual = digest(path)
            require(actual in (owned.get(path), pending.get(path)), path)
            owned[path] = actual
    return owned


def write(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    fp = NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(fp.name)
    try:
        with fp:
            fp.write(content)
            os.fchmod(fp.fileno(), mode)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def save_inventory(owned, pending=None, *, removing=False):
    record = dict(roots=roots(), files={str(k): v for k, v in owned.items()})
    if removing:
        record["removing"] = True
    if pending:
        record["pending"] = {str(k): v for k, v in pending.items()}
    write(MARKER, json.dumps(record, sort_keys=True).encode(), 0o600)


def service(*args, capture=False):
    return subprocess.run(["systemctl", "--user", *args], check=True, text=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def check_unit(allow_missing=False):
    fragment = service("show", UNIT.name, "-p", "FragmentPath", "--value", capture=True).strip()
    if not fragment and allow_missing:
        return
    require(bool(fragment) and Path(fragment).resolve() == UNIT.resolve(), fragment or UNIT)


def install(owned):
    files = targets()
    for path in files:
        require(not path.is_symlink() and (not path.exists() or path in owned), path)
        safe_parents(path)
    check_unit(allow_missing=True)
    contents = {path: src.read_bytes() if src else b"" for path, src in files.items()}
    pending = {p: sha256(data).hexdigest() for p, data in contents.items()}
    # Persist both possible digests before the first replacement. After a
    # hard interruption, retry/removal can recognize just the files written.
    save_inventory(owned, pending)
    original = UNIT.read_bytes() if UNIT.exists() else None
    write(UNIT, contents.pop(UNIT))
    try:
        service("daemon-reload")
        check_unit()
    except (SystemExit, OSError, subprocess.CalledProcessError):
        if UNIT.is_file() and digest(UNIT) == pending[UNIT]:
            if original is None:
                UNIT.unlink()
            else:
                write(UNIT, original)
        if owned:
            save_inventory(owned)
        else:
            MARKER.unlink()
            if not any(LIB.iterdir()):
                LIB.rmdir()
        raise
    for path, content in contents.items():
        write(path, content)
    save_inventory({**owned, **pending})
    check_unit()
    for action in ("enable", "restart", "is-active"):
        service(action, UNIT.name)


def uninstall(owned):
    if UNIT in owned:
        require(UNIT.is_file(), UNIT)
        check_unit()
    # Convert legacy markers before disabling the unit removes its enable link.
    save_inventory(owned, removing=True)
    if UNIT in owned:
        service("disable", "--now", UNIT.name)
    parents = set()
    for path in owned:
        if path == UNIT:
            continue
        path.unlink(missing_ok=True)
        if path == CATALOG:
            continue
        for parent in path.parents:
            parents.add(parent)
            if parent in APPLETS or parent == LIB:
                break
    for parent in sorted(parents | {LIB}, key=lambda p: len(p.parts), reverse=True):
        if parent == LIB or LIB in parent.parents:
            cache = parent/"__pycache__"
            if cache.is_dir() and not cache.is_symlink():
                for entry in cache.glob("*.pyc"):
                    match = re.fullmatch(r"([\w]+)\.cpython-\d+t?(?:\.opt-\d+)?\.pyc", entry.name)
                    if match and parent/(match[1]+".py") in owned and entry.is_file():
                        entry.unlink()
                if not any(cache.iterdir()):
                    cache.rmdir()
        if parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
    if UNIT in owned:
        require(digest(UNIT) == owned[UNIT], UNIT)
        UNIT.unlink()
    service("daemon-reload")
    MARKER.unlink()
    if not any(LIB.iterdir()):
        try:
            LIB.rmdir()
        except OSError:
            # The parent may be read-only even when deleting the contents
            # succeeded. Keep the empty installation recognizable for retry.
            save_inventory({}, removing=True)
            raise


if __name__ == "__main__":
    try:
        if sys.argv[1:] not in (["install"], ["uninstall"], ["install", "--repair-legacy"]):
            raise SystemExit("Expected install or uninstall")
        installing = sys.argv[1] == "install"
        owned = inventory(installing, repair=len(sys.argv) == 3)
        (install if installing else uninstall)(owned)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"PanelScope {sys.argv[1]} failed: {exc}") from exc
