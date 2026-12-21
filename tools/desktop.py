# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Host side of the development desktop. Only Bubblewrap starts guest programs."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

from .mock import PROFILES, SCENARIOS

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "build" / "desktop"
NAMESPACES = ("pid", "user", "mnt", "ipc", "net")


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="./dev.sh")
    commands = parser.add_subparsers(dest="action", required=True)
    start = commands.add_parser("desktop", description="Run a private KDE test desktop in the foreground.")
    start.add_argument("--mock", action="store_true", help="simulate all counters")
    start.add_argument("--mock-gpu", choices=PROFILES, help="implies --mock")
    start.add_argument("--scenario", choices=SCENARIOS, help="implies --mock")
    start.add_argument("--device", type=int, default=0, choices=(0, 1))
    start.add_argument("--width", type=int, default=1280)
    start.add_argument("--height", type=int, default=800)
    start.add_argument("--headless", action="store_true", help="virtual output without a host display")
    for action in ("status", "reload", "stop", "reset"):
        commands.add_parser(action)
    args = parser.parse_args(argv)
    if args.action == "desktop":
        if args.mock or args.scenario:
            args.mock_gpu = args.mock_gpu or "amd"
        if not (800 <= args.width <= 3840 and 600 <= args.height <= 2160):
            parser.error("Choose a size between 800x600 and 3840x2160")
        if args.device and args.scenario != "dual":
            parser.error("--device 1 requires --scenario dual")
    return args


def parent_display():
    display = os.environ.get("WAYLAND_DISPLAY", "")
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    path = Path(display)
    if not path.is_absolute():
        path = Path(runtime) / path
    if not display or not path.is_absolute() or not path.is_socket():
        raise RuntimeError("No parent Wayland display. Use --headless for automated tests.")
    return path


def sandbox(args, lab):
    if os.getuid() == 0:
        raise RuntimeError("Run as an ordinary user, without sudo.")
    for name in ("bwrap", "dbus-run-session", "kwin_wayland", "plasmashell", "kquitapp6"):
        if not shutil.which(name, path="/usr/bin:/bin"):
            raise RuntimeError(f"Missing dependency: {name}")
    command = [
        "/usr/bin/bwrap", "--unshare-all", "--new-session", "--die-with-parent", "--clearenv",
        "--hostname", "panelscope-test", "--proc", "/proc", "--dev", "/dev",
        "--tmpfs", "/tmp", "--tmpfs", "/run", "--perms", "0700", "--dir", "/run/desktop",
        "--ro-bind", "/usr", "/usr", "--dir", "/var", "--symlink", "/run", "/var/run",
        "--bind", str(lab / "profile"), "/home/test",
        "--bind", str(lab / "control"), "/control",
    ]
    for path in ("/bin", "/sbin", "/lib", "/lib64"):
        if Path(path).is_symlink():
            command += ["--symlink", os.readlink(path), path]
        elif Path(path).exists():
            command += ["--ro-bind", path, path]
    for path in ("/etc/ld.so.cache", "/etc/localtime", "/etc/fonts", "/etc/dbus-1",
                 "/etc/xdg", "/etc/alternatives", "/etc/os-release", "/var/cache/fontconfig"):
        command += ["--ro-bind-try", path, path]
    for filename in ("passwd", "group", "machine-id"):
        command += ["--ro-bind", str(lab / filename), "/etc/" + filename]
    for src in ("backend", "tools", "ui", "stage.py"):
        command += ["--ro-bind", str(ROOT / src), "/src/" + src]
    if not args.headless:
        command += ["--ro-bind", str(parent_display()), "/run/parent-wayland"]
    if not args.mock_gpu:
        for path in ("/sys/devices", "/sys/class/drm", "/sys/class/hwmon", "/sys/bus/pci/drivers"):
            command += ["--ro-bind-try", path, path]
    env = {
        "PATH": "/usr/bin:/bin", "HOME": "/home/test", "USER": "test", "LOGNAME": "test",
        "LANGUAGE": os.environ.get("LANGUAGE", ""),
        "LANG": os.environ.get("LANG", "C.UTF-8"), "XDG_RUNTIME_DIR": "/run/desktop",
        "XDG_DATA_HOME": "/home/test/.local/share", "XDG_CONFIG_HOME": "/home/test/.config",
        "XDG_STATE_HOME": "/home/test/.local/state", "XDG_CACHE_HOME": "/home/test/.cache",
        "XDG_MENU_PREFIX": "plasma-", "XDG_SESSION_TYPE": "wayland",
        "XDG_CURRENT_DESKTOP": "KDE", "KDE_SESSION_VERSION": "6",
        "WAYLAND_DISPLAY": "wayland-test", "QT_QPA_PLATFORM": "wayland",
        "QT_QUICK_BACKEND": "software", "LIBGL_ALWAYS_SOFTWARE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    env["PANELSCOPE_PARENT_NS"] = json.dumps({
        key: os.readlink("/proc/self/ns/" + key) for key in NAMESPACES
    })
    for key, value in env.items():
        command += ["--setenv", key, value]
    command += ["--chdir", "/src", "--", "dbus-run-session", "--", "/usr/bin/python3",
                "-m", "tools.desktop_session", "session", json.dumps(vars(args))]
    return command


def start(args, lab):
    for name in ("profile", "control"):
        path = lab / name
        if path.is_symlink():
            raise RuntimeError("Refusing a symlinked desktop directory")
        path.mkdir(mode=0o700, exist_ok=True)
    (lab / "control/socket").unlink(missing_ok=True)
    uid, gid = os.getuid(), os.getgid()
    files = {"passwd": f"root:x:0:0:root:/root:/bin/sh\ntest:x:{uid}:{gid}:PanelScope:/home/test:/bin/sh",
             "group": f"root:x:0:\ntest:x:{gid}:", "machine-id": os.urandom(16).hex()}
    for name, value in files.items():
        if not (lab / name).exists():
            with (lab / name).open("x") as fp:
                print(value, file=fp)
    cmd = sandbox(args, lab)
    print(f"Starting isolated KDE desktop. Logs: {lab}/session.log", flush=True)
    if (lab / "session.log").is_symlink():
        raise RuntimeError("Refusing a symlinked session log")
    with (lab / "session.log").open("w") as log:
        try:
            result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stderr=log)
        finally:
            (lab / "control/socket").unlink(missing_ok=True)
    if result.returncode:
        raise RuntimeError(f"Desktop exited ({result.returncode}). Check Bubblewrap support "
                           f"and {lab}/session.log. No unisolated fallback.")


def request(action):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(45)
        try:
            client.connect("control/socket")
        except (ConnectionRefusedError, FileNotFoundError):
            raise RuntimeError("Test desktop is not running or not yet ready.") from None
        client.sendall(action.encode("ascii"))
        client.shutdown(socket.SHUT_WR)
        with client.makefile() as fp:
            try:
                result = json.load(fp)
            except ValueError:
                raise RuntimeError("Test session closed unexpectedly. See build/desktop/session.log") from None
        if "error" in result:
            raise RuntimeError(result["error"])
        return result


def lock(fp, wait=0):
    limit = time.monotonic() + wait
    while True:
        try:
            fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            if time.monotonic() >= limit:
                return False
            time.sleep(.1)


def main(argv):
    args = parse_args(argv)
    os.umask(0o077)
    if LAB.is_symlink() or LAB.parent.is_symlink():
        raise RuntimeError("Refusing a symlinked desktop workspace")
    LAB.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chdir(LAB)  # Short relative socket name even for deeply nested checkouts.
    with open("lock", "a") as fp:
        idle = lock(fp)
        if args.action == "desktop":
            if not idle:
                raise RuntimeError("Test desktop already running. Use ./dev.sh status")
            start(args, LAB)
        elif args.action in ("stop", "reset"):
            if not idle:
                request("stop")
                if not lock(fp, wait=12):
                    raise RuntimeError("Test desktop is still exiting. Profile untouched.")
            print("Test desktop stopped.")
            if args.action == "reset" and (LAB / "profile").exists():
                backup = LAB / f"previous-{time.time_ns()}"
                (LAB / "profile").rename(backup)
                print(f"Previous test profile: {backup}\nNext launch starts with defaults.")
        elif idle:
            raise RuntimeError("No test desktop running.")
        else:
            print(json.dumps(request(args.action), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError, ValueError) as exc:
        sys.exit(f"PanelScope: {exc}")
