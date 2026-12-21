import QtQuick

Canvas {
    id: plot
    property var history: []
    property color primary: "#4464ac"
    property color secondary: "#89501d"
    property bool single: true
    property bool bars: false
    implicitWidth: 48
    implicitHeight: 30
    antialiasing: true
    onHistoryChanged: requestPaint()
    onPrimaryChanged: requestPaint()
    onSecondaryChanged: requestPaint()
    onSingleChanged: requestPaint()
    onBarsChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    onPaint: {
        const ctx = getContext("2d")
        ctx.reset()
        // Bluecurve inset edge, with a single 50% guide.
        ctx.fillStyle = "#ffffff"
        ctx.fillRect(0,0,width,height)
        ctx.fillStyle = "#8d8d8d"
        ctx.fillRect(0,0,width-1,height-1)
        ctx.fillStyle = "#fafafa"
        ctx.fillRect(1,1,width-2,height-2)
        ctx.fillStyle = "#d6d6d6"
        for (let x=2; x<width-2; x+=4)
            ctx.fillRect(x,Math.floor(height/2),2,1)

        const points = plot.history
        const count = points.length
        if (!count) return
        if (plot.bars) {
            // 15 two-pixel columns with one-pixel gaps fit the 44 px inset.
            const bottom = height - 2
            const fill = ctx.createLinearGradient(0, 2, 0, bottom)
            fill.addColorStop(0, "#94a9d2")
            fill.addColorStop(1, plot.primary)
            ctx.fillStyle = fill
            for (let i=0; i<Math.min(count, 15); ++i) {
                const value = points[count-1-i][0]
                if (!Number.isFinite(value) || value <= 0) continue
                const h = Math.max(1, Math.round((height-4)*Math.min(100, value)/100))
                ctx.fillRect(width-4-i*3, bottom-h, 2, h)
            }
            return
        }
        ctx.lineJoin = "round"
        ctx.lineCap = "round"
        // Draw VRAM first to keep short core peaks legible at crossings.
        for (let series=plot.single ? 0 : points[0].length-1; series>=0; --series) {
            ctx.strokeStyle = series ? plot.secondary : plot.primary
            ctx.lineWidth = series ? 1.45 : 1.55
            ctx.beginPath()
            for (let i=0; i<count; ++i) {
                const x = width-2-(count-1-i)*(width-4)/24
                const y = height-2-Math.min(100,Math.max(0,points[i][series]))*(height-4)/100
                if (i===0) ctx.moveTo(x,y)
                else ctx.lineTo(x,y)
                if (count===1) ctx.lineTo(x-.5,y)
            }
            ctx.stroke()
        }
    }
}
