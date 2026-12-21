import QtQuick
import org.kde.plasma.workspace.dbus as DBus

Timer {
    id: poll
    property string mode
    property var snapshot: ({})
    property bool failed: false
    property bool pending: false
    interval: 1000
    repeat: true
    triggeredOnStart: true
    onTriggered: {
        if (pending) return
        pending = true
        DBus.SessionBus.asyncCall({
            service: "org.panelscope.Monitor", path: "/Panel",
            iface: "org.panelscope.Monitor", member: "Snapshot",
            arguments: [String(poll.mode)]
        }, reply => {
            pending = false
            failed = false
            snapshot = JSON.parse(reply.value)
        }, () => {
            pending = false
            failed = true
        })
    }
}
