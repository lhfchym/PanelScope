// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Timer {
    id: poll
    property string mode
    property int refreshMs: 1000
    property bool detail: false
    property var snapshot: ({})
    property bool failed: false
    property bool pending: false
    property int skipped: 0
    property string previous: ""
    // Keep process delta baselines alive between five-second repaints.
    interval: detail && refreshMs === 5000 ? 1000 : refreshMs
    repeat: true
    triggeredOnStart: true
    onRunningChanged: skipped = 0
    onRefreshMsChanged: skipped = 0
    onModeChanged: { previous = ""; failed = false; skipped = 0; snapshot = ({}) }
    function fail() {
        previous = ""
        failed = true
        skipped = 0
        snapshot = ({})
    }
    onTriggered: {
        if (pending || !mode) return
        pending = true
        const requested = mode
        DBus.SessionBus.asyncCall({
            service: "org.panelscope.Monitor", path: "/Panel",
            iface: "org.panelscope.Monitor", member: "Snapshot",
            arguments: [String((refreshMs === 500 ? "fast:" : "") + requested)]
        }, reply => {
            pending = false
            if (requested !== mode) return
            if (skipped > 0 && !failed) { skipped--; return }
            // Unchanged device lists and idle readings need no new bindings or paint.
            if (!detail && previous && previous === reply.value) return
            try {
                snapshot = JSON.parse(reply.value)
                if (!snapshot || typeof snapshot !== "object" || Array.isArray(snapshot)) return fail()
            } catch (error) {
                return fail()
            }
            if (!detail) previous = reply.value
            failed = false
            skipped = Math.max(0, refreshMs / interval - 1)
        }, () => {
            pending = false
            if (requested === mode) fail()
        })
    }
}
