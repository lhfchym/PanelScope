// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import org.kde.plasma.plasmoid
import "Mode.js" as Mode

WallpaperItem {
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: "#263e74" }
            GradientStop { position: .67; color: "#486fb4" }
            GradientStop { position: 1; color: "#294881" }
        }
        Canvas {
            anchors.fill: parent
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                const ctx = getContext("2d")
                ctx.reset()
                const w = width, h = height
                for (let n = 0; n < 4; ++n) {
                    ctx.beginPath()
                    ctx.moveTo(0, h*(.42 + .083*n))
                    ctx.bezierCurveTo(w*.32, h*(.97-.09*n), w*.71, h*(.52+.11*n), w, h*(.84-.095*n))
                    ctx.lineTo(w,h)
                    ctx.lineTo(0,h)
                    ctx.closePath()
                    ctx.fillStyle = n%2 ? "#1c254777" : "#1876b2ff"
                    ctx.strokeStyle = "#337aaeff"
                    ctx.fill()
                    ctx.stroke()
                }
            }
        }
        Column {
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -parent.height * .07
            spacing: 8
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "PanelScope"
                font.pixelSize: 44
                font.bold: true
                color: "white"
                style: Text.Raised
                styleColor: "#1c3965"
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "KDE 测试桌面   ·   " + Mode.caption
                color: "#e1ecff"
                font.pixelSize: 18
            }
        }
        Text {
            anchors { right: parent.right; bottom: parent.bottom; margins: 22 }
            text: "./dev.sh reload   重新加载      ./dev.sh stop   关闭测试桌面"
            color: "#e1ecff"
            font.pixelSize: 14
        }
    }
}
