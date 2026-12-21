import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Rank.js" as Rank
import "Readouts.js" as Readouts

Item {
    id: face
    required property string mode
    property var sample: ({})
    property int style: 2
    property int readoutLayout: 2
    property int primaryReading: 0
    property int secondaryReading: 1
    property bool alertColors: false
    property int warningLevel: 80
    property int criticalLevel: 95
    property bool temperature: false
    property bool capacity: false
    property color foreground: Kirigami.Theme.textColor
    property bool expanded: false
    signal toggleRequested(bool open)
    signal monitorRequested()

    readonly property bool cpu: mode === "cpu"
    readonly property bool ring: style === 0
    readonly property bool chart: style === 1
    readonly property bool meter: style === 2
    readonly property bool named: !ring && readoutLayout === 2
    readonly property bool dual: !ring && readoutLayout === 3
    readonly property bool large: !ring && readoutLayout === 1
    readonly property int second: Readouts.second(primaryReading, secondaryReading)
    readonly property real value: sample[mode] ?? -1
    readonly property color accent: !alertColors || value < warningLevel ? "#4464ac"
                                    : value >= criticalLevel ? "#bc3531" : "#be681b"
    readonly property int readoutWidth: {
        if (ring) return temperature ? 44 : 0
        if (!readoutLayout) return 0
        return Math.max(Readouts.width(cpu, primaryReading, large),
                        dual ? Readouts.width(cpu, second, false) : 0)
    }
    implicitWidth: (meter ? 16 : chart ? 48 : 30) + readoutWidth
    implicitHeight: 30
    Layout.minimumWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth
    Layout.preferredHeight: implicitHeight

    UsageRing {
        visible: face.ring
        enabled: false
        height: parent.height
        foreground: face.foreground
        accent: face.accent
        value: face.value
        label: face.capacity ? Rank.compactCapacity(face.sample.used)
                             : Readouts.text(face.cpu, 0, face.sample)
    }
    MiniTrend {
        visible: face.chart
        height: parent.height
        primary: face.accent
        history: face.sample.history || []
    }
    // The inset track stays in the same 16 px slot regardless of the readout.
    Rectangle {
        id: track
        visible: face.meter
        x: 2
        anchors.verticalCenter: parent.verticalCenter
        width: 12
        height: Math.max(4, Math.floor(face.height)-2)
        color: "#969da6"
        Rectangle {
            x: 1; y: 1
            width: parent.width-1; height: parent.height-1
            color: "#ffffff"
        }
        Rectangle {
            x: 1; y: 1
            width: parent.width-2; height: parent.height-2
            color: "#d4d8dd"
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
    component Reading: Text {
        width: face.readoutWidth
        anchors.right: parent.right
        visible: width > 0
        color: face.foreground
        font.features: { "tnum": 1 }
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 9
        textFormat: Text.PlainText
        renderType: Text.NativeRendering
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
    }
    Reading {
        objectName: "mainReading"
        y: face.named ? face.height-height : 0
        height: face.named || face.dual ? Math.ceil(face.height*.52) : face.height
        font.pixelSize: Math.min(face.large ? 17 : 14, Math.max(9, height-1))
        font.weight: Font.DemiBold
        text: face.ring ? Readouts.text(true, 1, face.sample)
                        : Readouts.text(face.cpu, face.primaryReading, face.sample)
    }
    Reading {
        objectName: "extraReading"
        visible: face.named || face.dual
        height: face.height - Math.ceil(face.height*.52)
        y: face.named ? 0 : face.height-height
        font.pixelSize: Math.min(face.named ? 11 : 12, Math.max(9, height-1))
        font.weight: Font.Medium
        color: Qt.alpha(face.foreground, .82)
        text: face.named ? (face.cpu ? "CPU" : "内存") : Readouts.text(face.cpu, face.second, face.sample)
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
