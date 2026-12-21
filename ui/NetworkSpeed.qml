import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "Rank.js" as Rank

Item {
    id: speeds
    property color foreground: Kirigami.Theme.textColor
    property var sample: ({})
    property int rateUnit: 0
    property int digits: 1
    property bool uploadFirst: false
    property bool twoRows: false
    property bool expanded: false
    signal directionRequested(bool up, bool wasOpen)
    signal monitorRequested()
    implicitHeight: 30
    implicitWidth: twoRows ? 144 : 288
    Layout.minimumWidth: implicitWidth
    Layout.maximumWidth: implicitWidth
    Layout.preferredWidth: implicitWidth
    Repeater {
        model: 2
        Text {
            required property int index
            readonly property bool up: (index === 1) !== speeds.uploadFirst
            width: speeds.twoRows ? speeds.width : speeds.width / 2
            height: speeds.twoRows ? speeds.height / 2 : speeds.height
            x: speeds.twoRows ? 0 : index * width
            y: speeds.twoRows ? index * height : 0
            text: (up ? "↑  " : "↓  ") + Rank.rate(up ? speeds.sample.up : speeds.sample.down,
                                                   speeds.rateUnit, speeds.digits)
            color: speeds.foreground
            font.pixelSize: speeds.twoRows ? 12 : 20
            fontSizeMode: Text.Fit
            minimumPixelSize: 9
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: Text.AlignHCenter
            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.MiddleButton | Qt.LeftButton
                property bool wasOpen: false
                onPressed: wasOpen = speeds.expanded
                onClicked: event => {
                    if (event.button === Qt.MiddleButton) speeds.monitorRequested()
                    else speeds.directionRequested(parent.up, wasOpen)
                }
            }
        }
    }
}
