// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import "../ui"

Rectangle {
    id: samplePanel
    width: 592
    height: 310
    color: "#b7bfcc"
    property int opened: 0
    property int direction: -1
    readonly property var stats: ({
        cpu: 38, ram: 52, usage: 67, used: 7.6*1073741824, total: 16*1073741824,
        history: Array.from({length:25}, (_,i) => [67+25*Math.sin(i*.74),47+8*Math.sin(i*.28)]),
        coreMHz: 2341, fan: 1234, down: 6746112, up: 226617,
    })
    component Strip: Rectangle {
        id: strip
        required property bool dark
        required property bool tall
        required property int thickness
        property bool wideMetrics: false
        color: dark ? "#343b46" : "#e6e6e6"
        readonly property color ink: dark ? "#f5f5f5" : "#171717"
        width: tall ? thickness : 506
        height: tall ? samplePanel.height : thickness
        GpuTrend {
            id: gpu
            vertical: strip.tall
            width: vertical ? strip.width : implicitWidth
            height: vertical ? implicitHeight : strip.height
            primaryReading: strip.wideMetrics ? 7 : 0
            secondaryReading: strip.wideMetrics ? 8 : 2
            sample: samplePanel.stats
            foreground: strip.ink
            onToggleRequested: samplePanel.opened++
        }
        SystemFace {
            id: cpu
            vertical: strip.tall
            mode: "cpu"
            x: vertical ? 0 : gpu.width+4
            y: vertical ? gpu.height+2 : 0
            width: vertical ? strip.width : implicitWidth
            height: vertical ? implicitHeight : strip.height
            foreground: strip.ink
            sample: samplePanel.stats
            onToggleRequested: samplePanel.opened++
        }
        SystemFace {
            id: memory
            vertical: strip.tall
            mode: "ram"
            x: vertical ? 0 : cpu.x+cpu.width+4
            y: vertical ? cpu.y+cpu.height+2 : 0
            width: vertical ? strip.width : implicitWidth
            height: vertical ? implicitHeight : strip.height
            foreground: strip.ink
            sample: samplePanel.stats
            onToggleRequested: samplePanel.opened++
        }
        NetworkSpeed {
            vertical: strip.tall
            x: vertical ? 0 : memory.x+memory.width+4
            y: vertical ? memory.y+memory.height+2 : 0
            width: vertical ? strip.width : implicitWidth
            height: vertical ? implicitHeight : strip.height
            foreground: strip.ink
            sample: samplePanel.stats
            onDirectionRequested: up => samplePanel.direction = up ? 1 : 0
        }
    }
    Strip { tall: true; thickness: 30; dark: false }
    Strip { tall: true; thickness: 46; dark: true; x: 34; wideMetrics: true }
    Column {
        x: 86
        anchors.verticalCenter: parent.verticalCenter
        spacing: 6
        Repeater {
            model: [24,30,36,40,48,56]
            Strip {
                required property int index
                required property int modelData
                tall: false
                dark: index%2 === 1
                thickness: modelData
            }
        }
    }
}
