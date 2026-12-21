# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Private side of ./dev.sh desktop. Must never run Plasma in the host PID space."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

from .desktop import NAMESPACES

CONTROL = Path("/control/socket")
PANEL = ("org.kde.plasma.kickoff", "org.kde.plasma.taskmanager", "org.kde.plasma.panelspacer",
         "org.panelscope.gpu", "org.panelscope.cpu", "org.panelscope.memory",
         "org.panelscope.network", "org.kde.plasma.digitalclock")
LAYOUT = """
// The D-Bus name can appear before Plasma creates the first desktop.
var spaces = desktops();
var info = {desktops: spaces.length, wallpaper: spaces.length ? spaces[0].wallpaperPlugin : "", panels: []};
for (var panel of panels()) {
    var entry = {edge: panel.location, height: panel.height, widgets: []};
    for (var widget of panel.widgets()) {
        if (widget.type.indexOf("org.panelscope.") === 0) {
            entry.widgets.push({type: widget.type, width: widget.geometry.width,
                                height: widget.geometry.height});
        }
    }
    info.panels.push(entry);
}
print(JSON.stringify(info));
"""


def verify_isolation(parent):
    for key in NAMESPACES:
        current = os.readlink("/proc/self/ns/" + key)
        if current == parent[key] or current != os.readlink("/proc/1/ns/" + key):
            raise RuntimeError(f"Missing private {key} namespace")
    if (Path("/proc/1/comm").read_text().strip() != "bwrap"
            or Path.home() != Path("/home/test") or Path.cwd() != Path("/src")
            or Path("/run/user").exists() or Path("/run/dbus/system_bus_socket").exists()
            or os.environ.get("XDG_RUNTIME_DIR") != "/run/desktop"
            or not os.environ.get("DBUS_SESSION_BUS_ADDRESS", "").startswith("unix:")):
        raise RuntimeError("Private desktop preflight failed")


def prepare_wallpaper(options):
    from stage import write_metadata

    dest = Path(os.environ["XDG_DATA_HOME"]) / "plasma/wallpapers/org.panelscope.test"
    shutil.copytree("tools/wallpaper", dest, dirs_exist_ok=True)
    write_metadata(dest, json.loads((dest / "metadata.json").read_text(encoding="utf-8")))
    caption = "隔离环境采集"
    if options["mock_gpu"]:
        vendor = options["mock_gpu"]
        if options["device"]:
            vendor = "intel" if vendor != "intel" else "amd"
        caption = "模拟数据 · " + vendor.upper()
        if options["scenario"]:
            caption += " / " + options["scenario"]
    (dest / "contents/ui/Mode.js").write_text("var caption = " + json.dumps(caption) + "\n")


def seed_layout():
    config = Path.home() / ".config"
    config.mkdir(exist_ok=True)
    (Path.home() / "Desktop").mkdir(exist_ok=True)
    layout = config / "plasma-org.kde.plasma.desktop-appletsrc"
    if layout.exists():
        return False
    with layout.open("x") as fp:
        print("[Containments][1]\nformfactor=2\nlastScreen=0\nlocation=3\nplugin=org.kde.panel", file=fp)
        for index, plugin in enumerate(PANEL, 2):
            print(f"\n[Containments][1][Applets][{index}]\nplugin={plugin}", file=fp)
        order = ";".join(str(i) for i in range(2, len(PANEL)+2))
        print(f"\n[Containments][1][General]\nAppletOrder={order}", file=fp)
    (config / "plasmashellrc").write_text(
        "[PlasmaViews][Panel 1]\nfloating=0\n\n[PlasmaViews][Panel 1][Defaults]\nthickness=38\n")
    return True


def ensure_alive(*children):
    for child in children:
        if child.poll() is not None:
            raise RuntimeError(f"{child.args[0]} exited with code {child.returncode}")


def launch_kwin(options):
    target = ["--virtual"] if options["headless"] else ["--wayland-display", "/run/parent-wayland"]
    cmd = ["kwin_wayland", *target, "--no-lockscreen", "--no-global-shortcuts", "--no-kactivities",
           "--width", str(options["width"]), "--height", str(options["height"]),
           "--socket", os.environ["WAYLAND_DISPLAY"]]
    child = subprocess.Popen(cmd, env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
    display = Path(os.environ["XDG_RUNTIME_DIR"]) / os.environ["WAYLAND_DISPLAY"]
    for _ in range(100):
        ensure_alive(child)
        if display.is_socket():
            return child
        time.sleep(.1)
    raise RuntimeError("Nested KWin did not create a display")


def collect(options):
    from backend.service import serve
    if options["mock_gpu"]:
        from .mock import MockCollector
        source = MockCollector(options["mock_gpu"], options["scenario"] or "normal",
                               options["device"])
    else:
        from backend.collector import Collector
        source = Collector()
    serve(source)


class Session:
    def __init__(self, bus, options):
        self.options = options
        self.bus = bus
        self.generation = 0
        self.wm = launch_kwin(options)

    def launch(self):
        from stage import prepare
        prepare_wallpaper(self.options)
        packages = Path(os.environ["XDG_DATA_HOME"]) / "plasma/plasmoids"
        prepare(packages, installed=packages)
        self.collector = subprocess.Popen([sys.executable, "-m", "tools.desktop_session",
                                           "collector", json.dumps(self.options)])
        self.shell = subprocess.Popen(["plasmashell", "--no-respawn"])
        self.generation += 1
        import dbus
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            ensure_alive(self.wm, self.shell, self.collector)
            try:
                if (self.bus.name_has_owner("org.kde.plasmashell")
                        and self.bus.name_has_owner("org.panelscope.Monitor")):
                    info = self.status()
                    if info["desktops"] and all(w["width"] > 0 for p in info["panels"] for w in p["widgets"]):
                        return info
            except (dbus.DBusException, ValueError):
                pass
            time.sleep(.2)
        raise RuntimeError("Plasma did not finish initializing")

    def status(self):
        shell = self.bus.get_object("org.kde.plasmashell", "/PlasmaShell", introspect=False)
        info = json.loads(shell.evaluateScript(LAYOUT, dbus_interface="org.kde.PlasmaShell", timeout=3))
        feed = self.bus.get_object("org.panelscope.Monitor", "/Panel", introspect=False)
        gpu = json.loads(feed.Snapshot("gpuSummary", dbus_interface="org.panelscope.Monitor", timeout=3))
        if not isinstance(info, dict) or not isinstance(gpu, dict):
            raise ValueError("Unexpected desktop status response")
        fake = self.options["mock_gpu"]
        info.update(pid_namespace=os.readlink("/proc/self/ns/pid"), generation=self.generation,
                    headless=self.options["headless"], mode="mock" if fake else "live",
                    gpu=gpu.get("name"), shell_pid=self.shell.pid)
        return info

    def close_apps(self):
        # Use the private session bus for a normal Plasma exit. Never signal plasmashell.
        subprocess.run(["kquitapp6", "plasmashell"], check=True, timeout=5)
        self.shell.wait(timeout=5)
        self.collector.terminate()
        self.collector.wait(timeout=3)

    def run(self, first):
        info = self.launch()
        if first:
            shell = self.bus.get_object("org.kde.plasmashell", "/PlasmaShell", introspect=False)
            shell.evaluateScript('for (var d of desktops()) d.wallpaperPlugin = "org.panelscope.test";',
                                 dbus_interface="org.kde.PlasmaShell", timeout=4)
            info = self.status()
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(str(CONTROL))
            listener.listen(2)
            listener.settimeout(.3)
            print("PanelScope desktop ready:", json.dumps(info, ensure_ascii=False), flush=True)
            while self.wm.poll() is None:
                ensure_alive(self.shell, self.collector)
                try:
                    client, _ = listener.accept()
                except socket.timeout:
                    continue
                with client:
                    client.settimeout(3)
                    try:
                        action = client.recv(64)
                    except (TimeoutError, ConnectionResetError):
                        continue
                    if action == b"status":
                        import dbus
                        try:
                            reply = self.status()
                        except (dbus.DBusException, ValueError, TypeError, TimeoutError):
                            # A slow or malformed reply must not end the guest session.
                            reply = {"error": "Desktop status temporarily unavailable. Try again."}
                    elif action in (b"reload", b"stop"):
                        self.close_apps()
                        reply = self.launch() if action == b"reload" else {"stopped": True}
                    else:
                        reply = {"error": "Unknown command"}
                    try:
                        client.sendall(json.dumps(reply).encode())
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                    if action == b"stop":
                        return


def main():
    role, raw = sys.argv[1:]
    options = json.loads(raw)
    verify_isolation(json.loads(os.environ["PANELSCOPE_PARENT_NS"]))
    if role == "collector":
        collect(options)
        return
    print("Private namespaces verified:", os.readlink("/proc/self/ns/pid"), flush=True)
    import dbus
    first = seed_layout()
    Session(dbus.SessionBus(), options).run(first)


if __name__ == "__main__":
    main()
