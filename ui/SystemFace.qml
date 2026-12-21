import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Rank.js" as Rank

Item {
    id: face
    required property string mode
    property var sample: ({})
    property int style: 0
    readonly property bool chart: style === 1
    readonly property bool meter: style === 2
    property bool temperature: false
    property bool capacity: false
    property color foreground: Kirigami.Theme.textColor
    property bool expanded: false
    signal toggleRequested(bool open)
    signal monitorRequested()
    readonly property real value: sample[mode] ?? -1
    readonly property string percentage: value < 0 ? "—" : Math.round(value)+"%"
    readonly property string degrees: Number.isFinite(sample.temp) ? sample.temp+"°C" : "—"
    readonly property int readoutWidth: meter ? 0 : chart && capacity ? 68 : chart || temperature ? 44 : 0
    implicitWidth: meter ? 16 : (chart ? 48 : 30) + readoutWidth
    implicitHeight: 30
    Layout.minimumWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth
    Layout.preferredHeight: implicitHeight

    UsageRing {
        visible: !face.chart && !face.meter
        enabled: false
        height: parent.height
        foreground: face.foreground
        value: face.value
        label: face.capacity ? Rank.compactCapacity(face.sample.used) : face.percentage
    }
    MiniTrend {
        visible: face.chart
        height: parent.height
        history: face.sample.history || []
    }
    Rectangle {
        id: column
        visible: face.meter
        anchors.centerIn: parent
        width: 10
        height: Math.max(3, Math.floor(face.height) - 2)
        readonly property bool available: Number.isFinite(face.value) && face.value >= 0
        readonly property int level: available ? Math.round((height-1)*Math.min(100, face.value)/100) : 0
        color: available ? "#bdd4e9" : "#d6d6d6"
        border.color: available ? "#406daa" : "#909090"
        Rectangle {
            x: 1
            y: column.height - 1 - height
            width: column.width - 2
            height: Math.min(column.height - 2, column.level)
            color: "#709dcb"
        }
        Rectangle {
            visible: column.available
            x: -2
            y: column.height - 1 - column.level
            width: column.width + 4
            height: 1
            color: "#cf1548"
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
