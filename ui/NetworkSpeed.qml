import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Rank.js" as Rank

Item {
    id: speeds
    property color foreground: Kirigami.Theme.textColor
    property var sample: ({})
    property bool expanded: false
    signal directionRequested(bool up, bool wasOpen)
    signal monitorRequested()
    implicitHeight: 30
    implicitWidth: 288
    Layout.minimumWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth
    Repeater {
        model: 2
        Text {
            required property int index
            width: speeds.width / 2
            x: index * width
            height: speeds.height
            text: (index ? "↑  " : "↓  ") + Rank.bytes(index ? speeds.sample.up : speeds.sample.down)+"/s"
            color: speeds.foreground
            font.pixelSize: 20
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 12
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: Text.AlignHCenter
            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.MiddleButton | Qt.LeftButton
                property bool wasOpen: false
                onPressed: wasOpen = speeds.expanded
                onClicked: event => {
                    if (event.button === Qt.MiddleButton) speeds.monitorRequested()
                    else speeds.directionRequested(parent.index === 1, wasOpen)
                }
            }
        }
    }
}
