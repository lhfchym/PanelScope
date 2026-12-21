import QtQuick
import "../ui"

Row {
    id: panel
    property bool stacked: false
    property bool bars: false
    property int direction: -1
    property bool ringOpen: false
    property int launches: 0
    SystemFace {
        mode: "cpu"
        sample: ({cpu: 37, temp: 54, history: [[100],[0],[50],[10]]})
        style: panel.bars ? 2 : panel.stacked ? 1 : 0
        temperature: panel.stacked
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
