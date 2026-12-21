// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// Plasma controls thickness. Only constrain the axis along the panel.
Item {
    property bool vertical: false
    property color foreground: Kirigami.Theme.textColor
    readonly property bool darkPanel: foreground.hslLightness > .6
    property int graphWidth
    property int readoutWidth
    property int readoutLayout
    readonly property int plotHeight: vertical ? 30 : height
    readonly property int plotWidth: vertical ? Math.min(width, graphWidth) : graphWidth
    readonly property int plotX: vertical ? Math.floor((width-plotWidth)/2) : 0
    readonly property int labelHeight: !vertical ? height : readoutWidth === 0 ? 0 :
        (readoutLayout === 1 ? 20 : 32) + (readoutWidth >= 58 ? 18 : 0)
    implicitWidth: vertical ? 30 : graphWidth + readoutWidth
    implicitHeight: vertical ? 30 + labelHeight : 30
    Layout.minimumWidth: vertical ? 0 : implicitWidth
    Layout.maximumWidth: vertical ? Infinity : implicitWidth
    Layout.preferredWidth: implicitWidth
    Layout.minimumHeight: vertical ? implicitHeight : 0
    Layout.maximumHeight: vertical ? implicitHeight : Infinity
    Layout.preferredHeight: implicitHeight
}
