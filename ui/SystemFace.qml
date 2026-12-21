import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Rank.js" as Rank

Item {
    id: face
    required property string mode
    property var sample: ({})
    property int style: 0
    readonly property bool chart: style === 1 || style === 2
    property bool temperature: false
    property bool capacity: false
    property color foreground: Kirigami.Theme.textColor
    property bool expanded: false
    signal toggleRequested(bool open)
    signal monitorRequested()
    readonly property real value: sample[mode] ?? -1
    readonly property string percentage: value < 0 ? "—" : Math.round(value)+"%"
    readonly property string degrees: Number.isFinite(sample.temp) ? sample.temp+"°C" : "—"
    readonly property int readoutWidth: chart && capacity ? 68 : chart || temperature ? 44 : 0
    implicitWidth: (chart ? 48 : 30) + readoutWidth
    implicitHeight: 30
    Layout.minimumWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth
    Layout.preferredHeight: implicitHeight

    UsageRing {
        visible: !face.chart
        enabled: false
        height: parent.height
        foreground: face.foreground
        value: face.value
        label: face.capacity ? Rank.compactCapacity(face.sample.used) : face.percentage
    }
    MiniTrend {
        visible: face.chart
        height: parent.height
        bars: face.style === 2
        history: {
            const samples = face.sample.history || []
            if (!bars || face.value < 0) return samples
            // Keep the newest bar in sync with the readout at 0.5 s refresh.
            return samples.slice(-15, -1).concat([[face.value]])
        }
    }
    Text {
        visible: face.readoutWidth > 0
        width: face.readoutWidth
        height: face.height
        anchors.right: parent.right
        text: !face.chart ? face.degrees : face.capacity ? Rank.bytes(face.sample.used)
              : face.percentage + (face.temperature ? "\n"+face.degrees : "")
        color: face.foreground
        font.pixelSize: face.chart && face.temperature ? 12 : 13
        font.weight: Font.DemiBold
        font.features: { "tnum": 1 }
        fontSizeMode: Text.Fit
        minimumPixelSize: 9
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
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
