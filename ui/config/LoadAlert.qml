// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "../i18n"
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

RowLayout {
    id: row
    property alias active: toggle.checked
    property int warningLevel: 80
    property int criticalLevel: 95

    component Threshold: Controls.SpinBox {
        enabled: row.active
        editable: true
        textFromValue: value => value+"%"
        valueFromText: text => parseInt(text, 10)
    }
    Controls.CheckBox {
        id: toggle
        text: Tr.i18n("Enable")
    }
    Controls.Label { text: Tr.i18n("Orange"); enabled: row.active }
    Threshold {
        Accessible.name: Tr.i18n("Warning threshold")
        from: 1
        to: row.criticalLevel-1
        value: Math.min(row.warningLevel, to)
        onValueModified: row.warningLevel = value
    }
    Controls.Label { text: Tr.i18n("Red"); enabled: row.active }
    Threshold {
        Accessible.name: Tr.i18n("Critical threshold")
        from: row.warningLevel+1
        to: 100
        value: Math.max(row.criticalLevel, from)
        onValueModified: row.criticalLevel = value
    }
}
