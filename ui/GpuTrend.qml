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
    MiniTrend {
        visible: plot.style !== 2
        width: plot.graphWidth
        height: parent.height
        primary: plot.coreColor
        secondary: plot.vramColor
        single: plot.style === 1
        history: plot.history
    }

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
