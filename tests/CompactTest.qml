// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import "../ui"

Row {
    id: panel
    property bool stacked: false
    property int direction: -1
    property bool ringOpen: false
    property int launches: 0
    SystemFace {
        mode: "cpu"
        sample: ({cpu: 37, temp: 54, history: [[25],[31],[37]]})
        style: panel.stacked ? 1 : 0
        readoutLayout: 3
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
