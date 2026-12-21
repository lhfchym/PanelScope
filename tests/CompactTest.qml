import QtQuick
import "../ui"

Row {
    id: panel
    property bool stacked: false
    property int direction: -1
    property bool ringOpen: false
    property int launches: 0
    UsageRing {
        value: 37
        expanded: panel.ringOpen
        onToggleRequested: open => panel.ringOpen = open
        onMonitorRequested: panel.launches++
    }
    NetworkSpeed {
        twoRows: panel.stacked
        uploadFirst: panel.stacked
        sample: ({down: 64410, up: 11878})
        onDirectionRequested: (up, wasOpen) => panel.direction = up ? 1 : 0
        onMonitorRequested: panel.launches++
    }
}
