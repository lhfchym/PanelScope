// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import "../ui"

Row {
    id: panel
    property real cpu: 52
    property real ram: 41
    property string opened: ""
    property int launches: 0

    SystemFace {
        mode: "cpu"
        style: 2
        readoutLayout: 0
        objectName: "meterCpu"
        temperature: true
        sample: ({cpu: panel.cpu, temp: 54})
        expanded: panel.opened === mode
        onToggleRequested: open => panel.opened = open ? mode : ""
        onMonitorRequested: panel.launches++
    }
    SystemFace {
        mode: "ram"
        style: 2
        readoutLayout: 0
        capacity: true
        sample: ({ram: panel.ram, used: 14*1073741824})
        expanded: panel.opened === mode
        onToggleRequested: open => panel.opened = open ? mode : ""
        onMonitorRequested: panel.launches++
    }
}
