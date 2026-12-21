// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "i18n"
import QtQuick
import "Rank.js" as Rank
import "Readouts.js" as Readouts

PanelFace {
    id: face
    required property string mode
    property var sample: ({})
    property int style: 2
    readoutLayout: 2
    property int primaryReading: 0
    property int secondaryReading: 1
    property bool alertColors: false
    property int warningLevel: 80
    property int criticalLevel: 95
    property bool temperature: false
    property bool capacity: false
    property bool expanded: false
    signal toggleRequested(bool open)
    signal monitorRequested()

    readonly property bool cpu: mode === "cpu"
    readonly property bool ring: style === 0
    readonly property bool chart: style === 1
    readonly property bool meter: style === 2
    readonly property bool dual: !ring && readoutLayout === 3
    readonly property bool large: !ring && readoutLayout === 1
    readonly property int second: Readouts.second(primaryReading, secondaryReading)
    readonly property real value: sample[mode] ?? -1
    readonly property color accent: Readouts.alertColor("#4464ac", value, alertColors, warningLevel, criticalLevel)
    readoutWidth: {
        if (ring) return temperature ? 44 : 0
        if (!readoutLayout) return 0
        return Math.max(Readouts.width(cpu, primaryReading, large),
                        dual ? Readouts.width(cpu, second, false) : 0)
    }
    graphWidth: meter ? 16 : chart ? 48 : 30

    UsageRing {
        visible: face.ring
        enabled: false
        x: face.plotX
        width: face.plotWidth
        height: face.plotHeight
        foreground: face.foreground
        accent: face.accent
        value: face.value
        label: face.capacity ? Rank.compactCapacity(face.sample.used)
                             : Readouts.text(face.cpu, 0, face.sample)
    }
    MiniTrend {
        visible: face.chart
        x: face.plotX
        width: face.plotWidth
        height: face.plotHeight
        dark: face.darkPanel
        primary: face.accent
        history: face.sample.history || []
    }
    // The inset track stays in the same 16 px slot regardless of the readout.
    Rectangle {
        id: track
        visible: face.meter
        x: face.plotX + 2
        y: 1
        width: 12
        height: Math.max(4, Math.floor(face.plotHeight)-2)
        color: "#969da6"
        Rectangle {
            x: 1; y: 1
            width: parent.width-1; height: parent.height-1
            color: "#ffffff"
        }
        Rectangle {
            x: 1; y: 1
            width: parent.width-2; height: parent.height-2
            color: face.darkPanel ? "#252a32" : "#d4d8dd"
            Rectangle {
                width: parent.width
                anchors.bottom: parent.bottom
                height: face.value > 0 ? Math.max(1, Math.round(parent.height*Math.min(100, face.value)/100)) : 0
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Qt.lighter(face.accent, 1.42) }
                    GradientStop { position: 1; color: face.accent }
                }
            }
        }
    }
    ReadoutBlock {
        vertical: face.vertical
        width: vertical && face.readoutWidth ? parent.width : face.readoutWidth
        height: face.labelHeight
        readoutLayout: face.ring ? (face.temperature ? 1 : 0) : face.readoutLayout
        foreground: face.foreground
        metricName: face.cpu ? "CPU" : Tr.i18n("RAM")
        primaryText: face.ring ? Readouts.text(true, 1, face.sample)
                               : Readouts.text(face.cpu, face.primaryReading, face.sample)
        secondaryText: Readouts.text(face.cpu, face.second, face.sample)
    }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.MiddleButton | Qt.LeftButton
        property bool wasOpen: false
        onPressed: wasOpen = face.expanded
        onClicked: event => {
            if (event.button === Qt.MiddleButton) face.monitorRequested()
            else face.toggleRequested(!wasOpen)
        }
    }
}
