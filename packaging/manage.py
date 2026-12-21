"""Own only files installed by PanelScope, including across XDG root changes."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
LIB = Path.home()/".local/lib/panelscope"
MARKER = LIB/".panelscope"
DATA = Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share")
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")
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
             LIB/"monitor.py": ROOT/"monitor.py"}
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


def legacy_inventory():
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

    adopt(UNIT, [digest(ROOT/"packaging/panelscope.service")])
    adopt(CATALOG, known["catalog"])
    for folder in APPLETS:
        if folder.exists():
            marker = folder/".panelscope"
            require(marker.is_file(), marker)
            adopt(marker, [sha256(b"").hexdigest()])
    for key, hashes in known.items():
        if key.startswith("lib/"):
            adopt(LIB/key[4:], hashes)
        elif key.startswith("applet/"):
            for folder in APPLETS:
                adopt(folder/key[7:], hashes)
    return owned


def inventory(install):
    require(all(p.is_absolute() for p in (LIB, CONFIG, DATA)), "XDG paths")
    for p in [LIB, *APPLETS, MARKER, UNIT, CATALOG]:
        require(not p.is_symlink(), p)
    if not MARKER.is_file():
        require(install and not LIB.exists(), LIB)
        for p in [*APPLETS, UNIT, CATALOG]:
            require(not p.exists(), p)
        return {}
    raw = MARKER.read_text()
    if raw:
        record = json.loads(raw)
        require(record["roots"] == roots(), "use the original installation directories")
        owned = {Path(key): value for key, value in record["files"].items()}
    else:
        owned = legacy_inventory()
    for path, expected in owned.items():
        require(".." not in path.parts and path != MARKER and
                (path in (UNIT, CATALOG) or any(folder in path.parents for folder in [LIB, *APPLETS])), path)
        safe_parents(path)
        require(not path.is_symlink() and (not path.exists() or digest(path) == expected), path)
    return owned


def write(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        tmp = Path(fp.name)
        fp.write(content)
        os.fchmod(fp.fileno(), mode)
    tmp.replace(path)


def service(*args, capture=False):
    return subprocess.run(["systemctl", "--user", *args], check=True, text=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def check_unit():
    fragment = service("show", UNIT.name, "-p", "FragmentPath", "--value", capture=True).strip()
    require(bool(fragment) and Path(fragment).resolve() == UNIT.resolve(), fragment or UNIT)


def install(owned):
    files = targets()
    for path in files:
        require(not path.is_symlink() and (not path.exists() or path in owned), path)
        safe_parents(path)
    try:
        for path, src in files.items():
            content = src.read_bytes() if src else b""
            write(path, content)
            owned[path] = sha256(content).hexdigest()
    finally:
        if owned:
            record = dict(roots=roots(), files={str(k): v for k, v in owned.items()})
            write(MARKER, json.dumps(record, sort_keys=True).encode(), 0o600)
    service("daemon-reload")
    check_unit()
    for action in ("enable", "restart", "is-active"):
        service(action, UNIT.name)


def uninstall(owned):
    if UNIT in owned and UNIT.exists():
        check_unit()
        service("disable", "--now", UNIT.name)
    parents = set()
    for path in owned:
        path.unlink(missing_ok=True)
        if path in (UNIT, CATALOG):
            continue
        for parent in path.parents:
            parents.add(parent)
            if parent in APPLETS or parent == LIB:
                break
    MARKER.unlink()
    for parent in sorted(parents | {LIB}, key=lambda p: len(p.parts), reverse=True):
        if parent == LIB or LIB in parent.parents:
            cache = parent/"__pycache__"
            if cache.is_dir() and not cache.is_symlink():
                for entry in cache.glob("*.pyc"):
                    if parent/(entry.name.split(".")[0]+".py") in owned:
                        entry.unlink()
                if not any(cache.iterdir()):
                    cache.rmdir()
        if parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
    service("daemon-reload")


if __name__ == "__main__":
    try:
        if sys.argv[1:] not in (["install"], ["uninstall"]):
            raise SystemExit("Expected install or uninstall")
        installing = sys.argv[1] == "install"
        owned = inventory(installing)
        (install if installing else uninstall)(owned)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"PanelScope {sys.argv[1]} failed: {exc}") from exc
