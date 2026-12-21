// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import org.kde.kirigami as Kirigami

// Geometry and typography are shared by the CPU, memory and GPU faces.
Item {
    id: block
    required property int readoutLayout
    required property string primaryText
    required property string secondaryText
    required property string metricName
    property color foreground: Kirigami.Theme.textColor
    property color primaryInk: foreground
    property color secondaryInk: Qt.alpha(foreground, .82)
    property bool vertical: false
    property bool compact: false
    readonly property bool named: readoutLayout === 2
    readonly property bool dual: readoutLayout === 3
    visible: readoutLayout > 0 && width > 0
    anchors.right: parent.right
    anchors.bottom: parent.bottom

    function fitUnit(value) {
        return vertical && width < 60 && height >= 38 ? value.replace(" ", "\n") : value
    }

    component Reading: Text {
        width: block.width
        rightPadding: block.compact ? 2 : 0
        font.features: { "tnum": 1 }
        fontSizeMode: Text.Fit
        minimumPixelSize: block.vertical || height < 12 ? 7 : 9
        wrapMode: block.vertical ? Text.WordWrap : Text.NoWrap
        maximumLineCount: block.vertical ? 2 : 1
        clip: true
        textFormat: Text.PlainText
        renderType: Text.NativeRendering
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: block.compact ? Text.AlignRight : Text.AlignHCenter
    }
    Reading {
        objectName: "mainReading"
        y: block.named ? block.height-height : 0
        height: block.named || block.dual ? Math.ceil(block.height*(block.compact ? .5 : .52)) : block.height
        font.pixelSize: Math.min(block.compact ? 12 : block.readoutLayout === 1 ? 17 : 14, Math.max(9, height-1))
        font.weight: Font.DemiBold
        color: block.primaryInk
        text: block.fitUnit(block.primaryText)
    }
    Reading {
        objectName: "extraReading"
        visible: block.named || block.dual
        height: block.height - Math.ceil(block.height*(block.compact ? .5 : .52))
        y: block.named ? 0 : block.height-height
        font.pixelSize: Math.min(block.named ? 11 : 12, Math.max(9, height-1))
        font.weight: block.compact ? Font.DemiBold : Font.Medium
        color: block.named ? Qt.alpha(block.foreground, .82) : block.secondaryInk
        text: block.named ? block.metricName : block.fitUnit(block.secondaryText)
    }
}
