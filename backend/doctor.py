# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Read-only installation checks. Keep imports usable before dependencies exist."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import sysconfig

from . import __version__


QML = ("QtQuick", "QtQuick.Layouts", "QtQuick.Controls", "QtQuick.Dialogs",
       "org.kde.ki18n", "org.kde.kirigami", "org.kde.kcmutils", "org.kde.kquickcontrols",
       "org.kde.plasma.core", "org.kde.plasma.configuration", "org.kde.plasma.plasmoid",
       "org.kde.plasma.plasma5support", "org.kde.plasma.workspace.dbus")


def run(*args):
    try:
        return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=4, text=True, errors="replace", check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def qtpaths(*args):
    # Arch ships the Qt tools outside the default PATH. Only use an
    # unversioned qtpaths inside a Qt 6 directory to avoid picking up Qt 5.
    qt6_bins = os.pathsep.join(("/usr/lib/qt6/bin", "/usr/lib64/qt6/bin"))
    tool = (shutil.which("qtpaths6") or shutil.which("qtpaths6", path=qt6_bins)
            or shutil.which("qtpaths", path=qt6_bins))
    return run(tool, *args) if tool else None


def qml_roots():
    dirs = [entry for key in ("QML2_IMPORT_PATH", "QML_IMPORT_PATH")
            for entry in os.environ.get(key, "").split(os.pathsep)]
    dirs.append(qtpaths("--query", "QT_INSTALL_QML"))
    arch = sysconfig.get_config_var("MULTIARCH")
    dirs.extend(f"{prefix}/{lib}/qt6/qml" for prefix in ("/usr", "/usr/local")
                for lib in ("lib", "lib64", f"lib/{arch}"))
    return [Path(d) for d in dirs if d and Path(d).is_absolute()]


def translation_context(roots):
    # Respect import precedence. Older plugins expose the same C++ class
    # name but only export the KI18n singleton, which Tr.qml cannot create.
    for root in roots:
        folder = root/"org/kde/ki18n"
        if not (folder/"qmldir").is_file():
            continue
        try:
            manifest = (folder/"qmldir").read_text()
            files = re.findall(r"(?m)^[ \t]*typeinfo[ \t]+(\S+)", manifest)
            for name in files:
                data = (folder/name).read_text()
                for component in re.split(r"\bComponent\s*\{", data):
                    if re.search(r"\b(?:isCreatable\s*:\s*false|isSingleton\s*:\s*true)\b", component):
                        continue
                    for exports in re.findall(r"\bexports\s*:\s*\[([^]]*)\]", component):
                        if re.search(r'"org\.kde\.ki18n/KLocalizedQmlContext(?:\s+[\d.]+)?"', exports):
                            return True
        except (OSError, UnicodeError):
            return False
        return False
    return False


def network_helper():
    name = "ksgrd_network_helper"
    for folder in ("libexec/ksysguard", "lib*/libexec/ksysguard",
                   "lib/*/libexec/ksysguard", "lib*/ksysguard", "libexec"):
        for path in Path("/usr").glob(folder + "/" + name):
            if path.is_file():
                return str(path)
    return shutil.which(name) or name


def helper_status(path):
    if not os.path.isfile(path):
        return "missing"
    if not os.access(path, os.X_OK):
        return "permission"
    try:
        # Linux file capabilities, low permitted word. Other grant mechanisms
        # are possible, so an absent flag only produces an advisory.
        data = os.getxattr(path, "security.capability")
        if int.from_bytes(data[4:8], "little") & (1 << 13):
            return "cap_net_raw"
    except OSError:
        pass
    return "unverified"


def inspect():
    required = {"Python >= 3.9": sys.version_info >= (3, 9)}
    for name in ("dbus", "gi.repository.GLibUnix", "gi.repository.GLib"):
        try:
            __import__(name)
            required[name] = True
        except (ImportError, ValueError, OSError):
            required[name] = False
    for tool in ("plasmashell", "msgfmt", "systemctl"):
        required[tool] = bool(shutil.which(tool))
    required["systemd --user"] = run("systemctl", "--user", "show", "-p", "Version", "--value") is not None
    roots = qml_roots()
    for module in QML:
        required[module] = any((root/module.replace(".", "/")/"qmldir").is_file() for root in roots)
    if required["org.kde.ki18n"]:
        required["KI18n 6.23+ (KLocalizedQmlContext)"] = translation_context(roots)
    from .gpu_backends import GPUDevices
    inventory = GPUDevices.system()
    try:
        return dict(required=required, network=helper_status(network_helper()),
                    drivers=inventory.status, gpu=bool(inventory.cards),
                    service=run("systemctl", "--user", "is-active", "panelscope.service") == "active")
    finally:
        inventory.close()


def report(data):
    print("PanelScope", __version__)
    missing = [key for key, value in data["required"].items() if not value]
    zh = (os.getenv("LANGUAGE") or os.getenv("LC_ALL") or os.getenv("LC_MESSAGES")
          or os.getenv("LANG", "")).startswith("zh")
    if missing:
        print(("缺少必需项 " if zh else "Missing requirements ") + ", ".join(missing), file=sys.stderr)
    else:
        print("必需依赖检查通过" if zh else "Required dependencies found")
    print("panelscope.service " + ("active" if data["service"] else "inactive / not installed"))
    print("ksgrd_network_helper " + data["network"])
    if data["network"] != "cap_net_raw":
        print("请检查发行版提供的进程流量工具和权限。网卡统计仍可使用。" if zh else
              "Check the distribution's helper and permissions. Interface totals still work.")
    for name, status in data.get("drivers", {}).items():
        if status not in ("gpu-absent", "gpu-unsupported"):
            print(name, status)
        if status == "nvml-binding":
            print("NVIDIA requires nvidia-ml-py (pynvml) for /usr/bin/python3")
    if not data["gpu"]:
        print("未检测到可用显卡，其他组件仍可使用。" if zh else
              "No supported GPU detected. Other widgets still work.")
    return int(bool(missing))


if __name__ == "__main__":
    sys.exit(report(inspect()))
