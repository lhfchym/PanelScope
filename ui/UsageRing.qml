// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: ring
    property color foreground: Kirigami.Theme.textColor
    property color accent: "#4464ac"
    property real value: -1
    property string label: value < 0 ? "—" : Math.round(value)+"%"
    property bool expanded: false
    signal toggleRequested(bool open)
    signal monitorRequested()
    implicitWidth: 30
    implicitHeight: 30
    Layout.minimumWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth
    onAccentChanged: dial.requestPaint()
    onValueChanged: dial.requestPaint()

    Canvas {
        id: dial
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height)
        height: width
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            const r = width / 2
            if (r <= 2) return
            ctx.lineWidth = 3.5
            ctx.strokeStyle = "#50888888"
            ctx.beginPath()
            ctx.arc(r,r,r-2,0,2*Math.PI)
            ctx.stroke()
            if (ring.value <= 0) return
            ctx.strokeStyle = ring.accent
            ctx.beginPath()
            ctx.arc(r,r,r-2,Math.PI/2,Math.PI/2 + Math.PI*ring.value/50)
            ctx.stroke()
        }
    }
    Text {
        anchors.centerIn: parent
        text: ring.label
        width: Math.max(1, dial.width - 7)
        horizontalAlignment: Text.AlignHCenter
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 8
        font.pixelSize: text.length > 3 ? 9 : 11
        color: ring.foreground
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.MiddleButton | Qt.LeftButton
        property bool wasOpen: false
        onPressed: wasOpen = ring.expanded
        onClicked: event => {
            if (event.button === Qt.MiddleButton) ring.monitorRequested()
            else ring.toggleRequested(!wasOpen)
        }
    }
}
