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
        text: "启用"
    }
    Controls.Label { text: "橙色"; enabled: row.active }
    Threshold {
        Accessible.name: "橙色提醒"
        from: 1
        to: row.criticalLevel-1
        value: row.warningLevel
        onValueModified: row.warningLevel = value
    }
    Controls.Label { text: "红色"; enabled: row.active }
    Threshold {
        Accessible.name: "红色提醒"
        from: row.warningLevel+1
        to: 100
        value: row.criticalLevel
        onValueModified: row.criticalLevel = value
    }
}
