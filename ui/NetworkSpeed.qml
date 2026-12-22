// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Rank.js" as Rank

Item {
    id: speeds
    property color foreground: Kirigami.Theme.textColor
    property var sample: ({})
    property int rateUnit: 0
    property int digits: 1
    property bool uploadFirst: false
    property bool vertical: false
    property bool twoRows: false
    readonly property bool stacked: vertical || twoRows
    property bool expanded: false
    signal directionRequested(bool up, bool wasOpen)
    signal monitorRequested()
    implicitHeight: vertical ? 96 : 30
    implicitWidth: vertical ? 30 : twoRows ? 144 : 288
    Layout.minimumHeight: vertical ? implicitHeight : 0
    Layout.maximumHeight: vertical ? implicitHeight : Infinity
    Layout.preferredHeight: implicitHeight
    Layout.minimumWidth: vertical ? 0 : implicitWidth
    Layout.maximumWidth: vertical ? Infinity : implicitWidth
    Layout.preferredWidth: implicitWidth
    FontMetrics { id: smallest; font.pixelSize: 7 }
    function verticalUnit(unit) {
        return smallest.advanceWidth(unit) <= width - 1 ? unit : unit.replace("bit/s", "b/s")
    }
    function verticalRate(value) {
        if (!Number.isFinite(value)) return "—"
        // Prefer the requested unit. Drop decimal places before switching
        // to a larger, explicitly labelled unit on narrow panels.
        for (let precision = digits; precision >= 0; --precision) {
            const parts = Rank.rate(value, rateUnit, precision).split(" ")
            parts[1] = verticalUnit(parts[1])
            if (parts.every(s => smallest.advanceWidth(s) <= width - 1))
                return parts.join("\n")
        }
        if (rateUnit === 3 && value >= 125000000) {
            const tera = value >= 125000000000
            return (value / (tera ? 125000000000 : 125000000)).toFixed(0)
                + "\n" + verticalUnit(tera ? "Tbit/s" : "Gbit/s")
        }
        return Rank.rate(value, 0, 0).replace(" ", "\n")
    }
    Repeater {
        model: 2
        Text {
            required property int index
            readonly property bool up: (index === 1) !== speeds.uploadFirst
            width: speeds.stacked ? speeds.width : speeds.width / 2
            height: speeds.stacked ? speeds.height / 2 : speeds.height
            x: speeds.stacked ? 0 : index * width
            y: speeds.stacked ? index * height : 0
            text: {
                const arrow = up ? "↑" : "↓"
                const value = up ? speeds.sample.up : speeds.sample.down
                return speeds.vertical ? arrow+"\n"+speeds.verticalRate(value)
                                       : arrow+"  "+Rank.rate(value, speeds.rateUnit, speeds.digits)
            }
            clip: true
            color: speeds.foreground
            font.pixelSize: speeds.stacked ? 12 : 20
            fontSizeMode: Text.Fit
            // Leave room for a wide system font after the compact fallback.
            minimumPixelSize: speeds.vertical ? 5 : 9
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: Text.AlignHCenter
            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.MiddleButton | Qt.LeftButton
                property bool wasOpen: false
                onPressed: wasOpen = speeds.expanded
                onClicked: event => {
                    if (event.button === Qt.MiddleButton) speeds.monitorRequested()
                    else speeds.directionRequested(parent.up, wasOpen)
                }
            }
        }
    }
}
