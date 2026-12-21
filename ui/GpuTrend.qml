import QtQuick
import QtQuick.Layouts

Item {
    id: plot
    property bool darkPanel: false
    property var sample: ({})
    readonly property var history: sample.history || []
    property bool expanded: false
    signal toggleRequested(bool open)
    signal monitorRequested()

    property int style: 0
    property bool showReadout: true
    property bool memoryPercent: false
    property color coreColor: "#4464ac"
    property color vramColor: "#89501d"
    readonly property int graphWidth: style === 2 ? 30 : 48
    readonly property int readoutWidth: style !== 2 && showReadout ? 40 : 0
    implicitWidth: graphWidth + readoutWidth
    implicitHeight: 30
    Layout.minimumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredHeight: implicitHeight

    UsageRing {
        visible: plot.style === 2
        enabled: false
        anchors.fill: parent
        accent: plot.coreColor
        value: plot.sample.usage ?? -1
    }
    Canvas {
        id: drawing
        visible: plot.style !== 2
        width: plot.graphWidth
        height: parent.height
        antialiasing: true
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
            ctx.lineJoin = "round"
            ctx.lineCap = "round"
            // Draw VRAM first to keep short core peaks legible at crossings.
            for (let series=plot.style === 1 ? 0 : points[0].length-1; series>=0; --series) {
                ctx.strokeStyle = series ? plot.vramColor : plot.coreColor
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
    onCoreColorChanged: drawing.requestPaint()
    onVramColorChanged: drawing.requestPaint()
    onStyleChanged: drawing.requestPaint()
    onHistoryChanged: drawing.requestPaint()

    component Readout: Text {
        visible: plot.readoutWidth > 0
        width: plot.readoutWidth
        height: plot.height / 2
        rightPadding: 2
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignRight
        font.pixelSize: 12
        font.weight: Font.DemiBold
        font.features: { "tnum": 1 }
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 10
        maximumLineCount: 1
        renderType: Text.NativeRendering
        textFormat: Text.PlainText
    }
    Readout {
        objectName: "coreReadout"
        x: plot.graphWidth
        color: plot.darkPanel ? "#acc7ff" : Qt.darker(plot.coreColor, 1.2)
        text: Number.isFinite(plot.sample.usage) ? Math.round(plot.sample.usage)+"%" : "—"
    }
    Readout {
        objectName: "vramReadout"
        x: plot.graphWidth
        y: height
        color: plot.darkPanel ? "#ffcd94" : Qt.darker(plot.vramColor, 1.12)
        text: !Number.isFinite(plot.sample.used) ? "—" : plot.memoryPercent
            ? (plot.sample.total ? Math.round(100*plot.sample.used/plot.sample.total)+"%" : "—")
            : (plot.sample.used / 1073741824).toFixed(1)+"G"
    }
    MouseArea {
        anchors.fill:parent
        acceptedButtons:Qt.LeftButton | Qt.MiddleButton
        property bool wasOpen:false
        onPressed:wasOpen=plot.expanded
        onClicked:event => {
            if (event.button===Qt.MiddleButton) plot.monitorRequested()
            else plot.toggleRequested(!wasOpen)
        }
    }
}
