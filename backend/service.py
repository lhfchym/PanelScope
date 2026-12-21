"""Expose a collector through the PanelScope session D-Bus API."""
import json
import os
import signal

import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib, GLibUnix

BUS = "org.panelscope.Monitor"


class Monitor(dbus.service.Object):
    def __init__(self, bus, collector):
        super().__init__(bus, "/Panel")
        self.collector = collector

    def tick(self):
        self.collector.tick()
        return GLib.SOURCE_CONTINUE

    @dbus.service.method(BUS, in_signature="s", out_signature="s")
    def Snapshot(self, mode):
        return json.dumps(self.collector.snapshot(mode), separators=(",", ":"))


def serve(collector):
    os.umask(0o077)
    DBusGMainLoop(set_as_default=True)
    name = dbus.service.BusName(BUS, bus=dbus.SessionBus(), do_not_queue=True)
    monitor = Monitor(name, collector)
    loop = GLib.MainLoop()
    try:
        monitor.tick()
        GLib.timeout_add(1000, monitor.tick)
        GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)
        loop.run()
    finally:
        collector.close()
