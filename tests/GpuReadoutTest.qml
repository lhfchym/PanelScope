// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import "../ui"
import "../ui/i18n"
import "../ui/Readouts.js" as Readouts

Rectangle {
    id: gallery
    width: 562
    height: 196
    color: "#e6e6e6"
    property int load: 47
    property int memory: 58
    property int opens: 0
    property int launches: 0

    Repeater {
        model: ["双折线", "核心折线", "核心告警", "显存告警"]
        Text {
            required property int index
            required property string modelData
            x: 90+116*index
            width: 108
            height: 28
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: Text.AlignHCenter
            text: modelData
            font.pixelSize: 13
            font.bold: true
            color: "#24375b"
        }
    }
    Repeater {
        model: Readouts.layouts()
        Item {
            id: line
            required property int index
            required property string modelData
            y: 28+index*42
            width: gallery.width
            height: 42
            Rectangle { width: parent.width; height: 1; color: "white" }
            Rectangle { width: parent.width; height: 1; y: 41; color: "#aaa" }
            Text {
                x: 12
                anchors.verticalCenter: parent.verticalCenter
                text: line.modelData
                font.pixelSize: 13
                color: "#292929"
            }
            Repeater {
                model: 4
                GpuTrend {
                    required property int index
                    objectName: "gpu-"+line.index+"-"+index
                    x: 90+116*index+Math.round((108-width)/2)
                    y: 6
                    foreground: "#171c25"
                    style: index === 1 ? 1 : 0
                    readoutLayout: line.index
                    primaryReading: [0,4,0,1][index]
                    secondaryReading: [2,6,1,0][index]
                    coreAlerts: index >= 2
                    vramAlerts: index >= 2
                    readonly property int usage: index === 2 ? 84 : gallery.load
                    readonly property int vram: index === 3 ? 96 : gallery.memory
                    sample: ({usage: usage, temp: 65, watts: 143,
                              used: vram < 0 ? null : vram*16*1073741824/100, total: 16*1073741824,
                              history: Array.from({length:25}, (_,i) => [
                                  usage+19*Math.sin((i-24)*.75)+9*Math.sin((i-24)*1.6),
                                  vram+4*Math.sin((i-24)*.37)])})
                    onToggleRequested: gallery.opens++
                    onMonitorRequested: gallery.launches++
                }
            }
        }
    }
}
