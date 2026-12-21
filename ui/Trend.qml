// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick

Rectangle {
    id: plot
    property var history: []
    property color primary: "#4464ac"
    property color secondary: "#89501d"
    onPrimaryChanged: drawing.requestPaint()
    onSecondaryChanged: drawing.requestPaint()
    property int span: 60
    onSpanChanged: drawing.requestPaint()
    property bool dark: false
    onDarkChanged: drawing.requestPaint()
    property bool network: false
    property bool cpu: false
    height: 46
    color: dark ? "#222831" : "#fafafa"
    border.color: "#929292"
    onHistoryChanged: drawing.requestPaint()
    Canvas {
        id: drawing
        anchors.fill: parent
        anchors.margins: 1
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            ctx.strokeStyle = plot.dark ? "#49515d" : "#cecece"
            ctx.lineWidth = 1
            ctx.setLineDash([1,2])
            ctx.beginPath()
            for (let i=1; i<6; ++i) {
                let x = Math.floor(width*i/6)+.5
                ctx.moveTo(x,0)
                ctx.lineTo(x,height)
            }
            for (let i=1; i<4; ++i) {
                let y = Math.floor(height*i/4)+.5
                ctx.moveTo(0,y)
                ctx.lineTo(width,y)
            }
            ctx.stroke()
            ctx.setLineDash([])
            const h = plot.history
            if (h.length<2) return
            let top = plot.network ? 1024 : plot.cpu ? 25 : 100
            for (let r of h)
                top = Math.max(top, ...r)
            for (let j=0; j<h[0].length; j++) {
                ctx.beginPath()
                const first = width*(plot.span-h.length)/(plot.span-1)
                for (let i=0; i<h.length; ++i) {
                    const x = first + width*i/(plot.span-1)
                    const y = height-1-(height-3)*h[i][j]/top
                    if (!i) ctx.moveTo(x,y)
                    else ctx.lineTo(x,y)
                }
                ctx.strokeStyle = j ? plot.secondary : plot.primary
                ctx.lineWidth = 1.4
                ctx.stroke()
                ctx.lineTo(width,height)
                ctx.lineTo(first,height)
                ctx.closePath()
                ctx.fillStyle = Qt.alpha(j ? plot.secondary : plot.primary, .09)
                ctx.fill()
            }
        }
    }
}
