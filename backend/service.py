"""Expose a collector through the PanelScope session D-Bus API."""
import json
import os
import signal
import time

import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib, GLibUnix

from .profiles import transfer

BUS = "org.panelscope.Monitor"


class Monitor(dbus.service.Object):
    def __init__(self, bus, collector):
        super().__init__(bus, "/Panel")
        self.collector = collector
        self.fast_until = 0
        self.intermediate = False
        self.replies = {}

    @dbus.service.method(BUS, in_signature="ssss", out_signature="s")
    def SettingsFile(self, action, widget, url, payload):
        return json.dumps(transfer(str(action), str(widget), str(url), str(payload)))

    def tick(self):
        if not self.intermediate:
            self.replies.clear()
            self.collector.tick()
        elif time.monotonic() < self.fast_until and hasattr(self.collector, "subtick"):
            self.replies.clear()
            self.collector.subtick()
        self.intermediate = not self.intermediate
        return GLib.SOURCE_CONTINUE

    @dbus.service.method(BUS, in_signature="s", out_signature="s")
    def Snapshot(self, mode):
        if mode.startswith("fast:"):
            self.fast_until = time.monotonic() + 1.5
            mode = mode[5:]
        # Multiple displays and applets can ask for the same sample. Bound
        # both the number and size of retained responses, including custom IDs.
        if mode in self.replies:
            return self.replies[mode]
        reply = json.dumps(self.collector.snapshot(mode), separators=(",", ":"))
        if len(self.replies) < 24 and len(mode) <= 128 and len(reply) <= 128*1024:
            self.replies[mode] = reply
        return reply


def serve(collector):
    os.umask(0o077)
    DBusGMainLoop(set_as_default=True)
    name = dbus.service.BusName(BUS, bus=dbus.SessionBus(), do_not_queue=True)
    monitor = Monitor(name, collector)
    loop = GLib.MainLoop()
    try:
        monitor.tick()
        GLib.timeout_add(500, monitor.tick)
        GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)
        loop.run()
    finally:
        collector.close()
