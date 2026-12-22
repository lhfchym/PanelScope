# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Expose a collector through the PanelScope session D-Bus API."""
import json
import logging
import os
import signal
from threading import Thread
import time

import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib, GLibUnix

from .profiles import transfer
from .diagnostics import formatted

BUS = "org.panelscope.Monitor"


class Monitor(dbus.service.Object):
    def __init__(self, bus, collector, stop=None):
        super().__init__(bus, "/Panel")
        self.collector = collector
        self.fast_until = 0
        self.intermediate = False
        self.replies = {}
        self.failures = 0
        self.stop = stop
        self.diagnosing = False

    @dbus.service.method(BUS, in_signature="", out_signature="s", async_callbacks=("success", "failure"))
    def Diagnostics(self, success, failure):
        # Journal/systemd queries can take seconds. Never block the sampling loop.
        if self.diagnosing:
            failure(dbus.DBusException("Diagnostics already running"))
            return
        self.diagnosing = True

        def finish(value):
            self.diagnosing = False
            if value:
                success(value)
            else:
                failure(dbus.DBusException("Diagnostics unavailable"))
            return GLib.SOURCE_REMOVE

        def collect():
            try:
                value = formatted()
            except Exception:
                value = None
            GLib.idle_add(finish, value)

        Thread(target=collect, daemon=True).start()

    @dbus.service.method(BUS, in_signature="ssss", out_signature="s")
    def SettingsFile(self, action, widget, url, payload):
        return json.dumps(transfer(str(action), str(widget), str(url), str(payload)))

    def tick(self):
        fast = self.intermediate
        self.intermediate = not self.intermediate
        if fast and (time.monotonic() >= self.fast_until or not hasattr(self.collector, "subtick")):
            return GLib.SOURCE_CONTINUE
        self.replies.clear()
        try:
            if fast and not self.failures:
                self.collector.subtick()
            else:
                self.collector.tick()
        except Exception:
            # GLib removes a timer whose Python callback throws. Retry a full
            # sample, then let the supervisor restart a persistently bad source.
            logging.exception("PanelScope sampling failed")
            self.failures += 1
            if self.failures >= 3 and self.stop:
                self.stop()
                return GLib.SOURCE_REMOVE
        else:
            self.failures = 0
        return GLib.SOURCE_CONTINUE

    @dbus.service.method(BUS, in_signature="s", out_signature="s")
    def Snapshot(self, mode):
        if self.failures:
            raise dbus.DBusException("Sample unavailable")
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
    loop = GLib.MainLoop()
    monitor = Monitor(name, collector, loop.quit)
    try:
        monitor.tick()
        GLib.timeout_add(500, monitor.tick)
        GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)
        loop.run()
        if monitor.failures >= 3:
            raise RuntimeError("Repeated sampling failures")
    finally:
        collector.close()
