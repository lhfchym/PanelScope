// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import "../ui"

Rectangle {
    id: gallery
    width: 478
    height: 168
    color: "#e6e6e6"
    property int load: 38
    property bool dark: false
    property int opens: 0
    property int launches: 0

    Repeater {
        model: 4
        Item {
            id: line
            required property int index
            x: 0
            y: index*42
            width: gallery.width
            height: 42
            Rectangle { anchors.fill: parent; color: gallery.dark ? "#2e333b" : "#e6e6e6" }
            Rectangle { width: parent.width; height: 1; color: gallery.dark ? "#666" : "white" }
            Rectangle { width: parent.width; height: 1; y: 41; color: "#aaa" }
            Text {
                x: 12
                anchors.verticalCenter: parent.verticalCenter
                text: ["仅图形", "单行大字", "名称＋大字", "上下双行"][line.index]
                font.pixelSize: 13
                color: gallery.dark ? "white" : "#292929"
            }
            Repeater {
                model: 4
                SystemFace {
                    required property int index
                    objectName: "system-"+line.index+"-"+index
                    mode: index%2 ? "ram" : "cpu"
                    style: index < 2 ? 2 : 1
                    readoutLayout: line.index
                    x: [89,164,248,360][index]
                    y: 6
                    foreground: gallery.dark ? "white" : "#171c25"
                    sample: ({cpu: gallery.load, ram: 54, temp: 61, used: 17.3*1073741824,
                              available: 14.7*1073741824, ghz: 3.74,
                              history: Array.from({length:25}, (_,i) => [cpu
                                  ? 38+26*Math.sin((i-24)*.81)+8*Math.sin((i-24)*1.7)
                                  : 54+7*Math.sin((i-24)*.3)])})
                    onToggleRequested: gallery.opens++
                    onMonitorRequested: gallery.launches++
                }
            }
        }
    }
}
