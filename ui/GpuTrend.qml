import "i18n"
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Readouts.js" as Readouts

Item {
    id: plot
    property color foreground: Kirigami.Theme.textColor
    readonly property bool darkPanel: foreground.hslLightness > .6
    property var sample: ({})
    readonly property var history: sample.history || []
    property bool expanded: false
    signal toggleRequested(bool open)
    signal monitorRequested()

    property int style: 0
    property int readoutLayout: 3
    property int primaryReading: 0
    property int secondaryReading: 2
    property bool coreAlerts: false
    property bool vramAlerts: false
    property int coreWarningLevel: 80
    property int coreCriticalLevel: 95
    property int vramWarningLevel: 80
    property int vramCriticalLevel: 95
    property color coreColor: "#4464ac"
    property color vramColor: "#89501d"
    readonly property int graphWidth: style === 2 ? 30 : 48
    readonly property int second: Readouts.second(primaryReading, secondaryReading)
    readonly property int readoutWidth: {
        if (style === 2 || readoutLayout <= 0) return 0
        return Math.max(Readouts.gpuWidth(primaryReading, readoutLayout),
                        readoutLayout === 3 ? Readouts.gpuWidth(second, readoutLayout) : 0)
    }
    readonly property color coreAccent: Readouts.alertColor(coreColor, sample.usage,
        coreAlerts, coreWarningLevel, coreCriticalLevel)
    readonly property color vramAccent: Readouts.alertColor(vramColor, Readouts.vramPercent(sample),
        vramAlerts, vramWarningLevel, vramCriticalLevel)

    function ink(metric) {
        if (metric > 3) return foreground
        const curve = metric === 0 ? coreAccent : vramAccent
        // Keep custom hues legible, including bright yellow on light panels.
        const luma = .2126*curve.r + .7152*curve.g + .0722*curve.b
        if (darkPanel)
            return luma >= .7 ? curve : Qt.tint(curve, Qt.rgba(1, 1, 1, (.7-luma)/(1-luma)))
        return Qt.darker(curve, Math.max(1.12, luma/.36))
    }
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
        foreground: plot.foreground
        accent: plot.coreAccent
        value: plot.sample.usage ?? -1
    }
    MiniTrend {
        visible: plot.style !== 2
        width: plot.graphWidth
        height: parent.height
        primary: plot.coreAccent
        secondary: plot.vramAccent
        single: plot.style === 1
        history: plot.history
    }

    ReadoutBlock {
        width: plot.readoutWidth
        readoutLayout: plot.style === 2 ? 0 : plot.readoutLayout
        foreground: plot.foreground
        compact: plot.readoutLayout === 3 && plot.readoutWidth === 40
        metricName: Readouts.gpuLabel(plot.primaryReading, plot.sample.shared)
        primaryText: Readouts.gpuText(plot.primaryReading, plot.sample)
        secondaryText: Readouts.gpuText(plot.second, plot.sample)
        primaryInk: plot.ink(plot.primaryReading)
        secondaryInk: plot.ink(plot.second)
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
