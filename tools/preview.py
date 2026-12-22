# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Launch the real QML widgets against a private D-Bus service."""
import argparse
from contextlib import contextmanager
import multiprocessing
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from backend.output import write_new
from .mock import MockCollector, PROFILES, SCENARIOS

MODES = {"all": "all", "cpu": "cpu", "memory": "ram", "network": "net", "gpu": "gpu"}


def arguments(argv):
    parser = argparse.ArgumentParser(prog="./dev.sh preview")
    parser.add_argument("widget", nargs="?", default="all", choices=MODES)
    parser.add_argument("--mock", action="store_true", help="use synthetic data for every widget")
    parser.add_argument("--mock-gpu", choices=PROFILES, help="implies --mock")
    parser.add_argument("--scenario", choices=SCENARIOS, help="GPU test case, implies --mock")
    parser.add_argument("--replay", type=Path, help="loop a local gpu-capture recording")
    parser.add_argument("--device", type=int, default=0, help="device index in replay or dual scenario")
    parser.add_argument("--theme", choices=("classic", "dark"), default="classic", help="panel background")
    parser.add_argument("--panel-height", type=int, default=30, metavar="PX")
    parser.add_argument("--expand", action="store_true", help="start with details expanded")
    parser.add_argument("--screenshot", type=Path, help="save a PNG to a new file and exit")
    args = parser.parse_args(argv)
    if not 24 <= args.panel_height <= 56:
        parser.error("panel height must be between 24 and 56 pixels")
    if args.replay is not None:
        from .gpu_trace import load
        if args.widget not in ("all", "gpu") or args.mock or args.mock_gpu or args.scenario:
            parser.error("replay requires GPU preview without simulated data")
        args.widget = "gpu"
        try:
            args.replay = load(args.replay)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        if not 0 <= args.device < len(args.replay["cards"]):
            parser.error("device index outside recording")
    elif args.device not in (0, 1) or (args.device and args.scenario != "dual"):
        parser.error("use --device 0 or --scenario dual --device 1")
    if args.screenshot and args.screenshot.exists():
        parser.error("screenshot already exists")
    return args


def collect(pipe, profile, scenario, device, state, replay):
    os.environ["XDG_STATE_HOME"] = state
    from gi.repository import GLib
    from backend.service import serve

    if replay is not None:
        from .gpu_trace import Replay
        source = Replay(replay, device)
    elif profile is None:
        from backend.collector import Collector
        source = Collector()
    else:
        source = MockCollector(profile, scenario, device)

    class PreviewSource:
        def tick(self):
            source.tick()

        def snapshot(self, mode):
            return source.snapshot(mode)

        def close(self):
            source.close()

    def reconfigure(fd, event):
        nonlocal source
        if event & GLib.IO_HUP:
            raise SystemExit
        source = MockCollector(*pipe.recv())
        return GLib.SOURCE_CONTINUE

    GLib.io_add_watch(pipe.fileno(), GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP, reconfigure)
    serve(PreviewSource())


def preload_ki18n():
    """Give KI18n's language-change watcher the GUI thread's affinity."""
    from PyQt6.QtCore import QCoreApplication, QLibrary

    # The library creates its watcher at load time. If the QML import thread
    # loads it first, Qt refuses to install the watcher on the application.
    # Leave module discovery and any missing-plugin diagnostics to QML.
    QLibrary("KF6I18nQml", 6, QCoreApplication.instance()).load()


def create_view(args, profile, sender, worker):
    from PyQt6.QtCore import QObject, QStandardPaths, QUrl, pyqtSlot
    from PyQt6.QtGui import QIcon
    from PyQt6.QtQuick import QQuickView

    class Controls(QObject):
        @pyqtSlot(str, str, int)
        def configure(self, name, scenario, device):
            if profile is not None and worker.is_alive():
                sender.send((name, scenario, device))

    preload_ki18n()
    if not QIcon.themeName():
        # Qt's offscreen platform has no desktop theme or filesystem icon paths.
        roots = QStandardPaths.standardLocations(QStandardPaths.StandardLocation.GenericDataLocation)
        QIcon.setThemeSearchPaths([str(Path(root) / "icons") for root in roots] + QIcon.themeSearchPaths())
        QIcon.setThemeName("breeze")
    view = QQuickView()
    controls = Controls(view)
    artwork = Path(__file__).resolve().parents[1] / "artwork"
    icon = QIcon(str(artwork / "panelscope.svg"))
    # Keep the scalable artwork for large sizes and use bolder strokes at panel sizes.
    for size, variant in ((16, 16), (22, 24), (24, 24), (32, 32)):
        small = QIcon(str(artwork / f"panelscope-{variant}.svg"))
        icon.addPixmap(small.pixmap(size, size))
    view.setIcon(icon)
    view.setTitle("PanelScope")
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    context = view.rootContext()
    context.setContextProperty("controls", controls)
    context.setContextProperty("settings", dict(
        widget=MODES[args.widget], simulated=profile is not None, replay=args.replay is not None,
        profiles=list(PROFILES), profile=profile or "amd",
        scenarios=list(SCENARIOS), scenario=args.scenario or "normal", device=args.device,
        dark=args.theme == "dark", panelHeight=args.panel_height, expand=args.expand))
    view.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("Preview.qml"))))
    if view.status() != QQuickView.Status.Ready:
        raise RuntimeError("Could not load preview QML")
    view.setMinimumWidth(660)
    view.setMinimumHeight(460)
    return view


def launch(args, profile, sender, worker):
    from PyQt6.QtCore import QTimer
    from PyQt6.QtGui import QGuiApplication

    app = QGuiApplication(["panelscope-preview"])
    view = create_view(args, profile, sender, worker)
    view.show()
    watchdog = QTimer()
    watchdog.timeout.connect(lambda: app.exit(1) if not worker.is_alive() else None)
    watchdog.start(500)

    if args.screenshot:
        def save():
            if not view.rootObject().property("ready"):
                print("Preview data unavailable", file=sys.stderr)
                app.exit(1)
                return
            from PyQt6.QtCore import QBuffer, QIODevice
            buffer = QBuffer()
            try:
                args.screenshot.parent.mkdir(parents=True, exist_ok=True)
                if not buffer.open(QIODevice.OpenModeFlag.WriteOnly) or not view.grabWindow().save(buffer, "PNG"):
                    raise OSError("PNG encoding failed")
                write_new(args.screenshot, bytes(buffer.data()))
            except OSError as exc:
                print("Could not save screenshot:", exc, file=sys.stderr)
                app.exit(1)
                return
            app.quit()

        QTimer.singleShot(2600, save)
    return app.exec()


@contextmanager
def session(args):
    profile = args.mock_gpu or ("amd" if args.mock or args.scenario else None)
    ctx = multiprocessing.get_context("spawn")
    with TemporaryDirectory(prefix="panelscope-preview-") as state:
        from stage import translations
        translations(Path(state))
        os.environ["XDG_DATA_DIRS"] = state + ":" + (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share")
        receiver, sender = ctx.Pipe(duplex=False)
        worker = ctx.Process(target=collect, args=(
            receiver, profile, args.scenario or "normal", args.device, state, args.replay))
        worker.start()
        receiver.close()
        try:
            yield profile, sender, worker
        finally:
            worker.terminate()
            worker.join(2)
            if worker.is_alive():
                worker.kill()
                worker.join()
            sender.close()


def main():
    args = arguments(sys.argv[1:])
    if args.screenshot:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
    with session(args) as connection:
        return launch(args, *connection)


if __name__ == "__main__":
    raise SystemExit(main())
