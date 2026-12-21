import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import "../ui"

Rectangle {
    id: window
    width: 740
    height: settings.expand ? 760 : 640
    color: "#e6e6e6"
    property string selected: settings.widget === "all" ? "gpu" : settings.widget
    property bool uploading: false
    readonly property bool dark: theme.currentIndex === 1
    readonly property color ink: dark ? "#f3f3f3" : "#171717"
    readonly property bool ready: !!popup.item && !!popup.item.d.history
        && !compact.failed && !graphics.failed
    readonly property bool dual: settings.scenarios[scenario.currentIndex] === "dual"

    Feed { id: compact; running: true; mode: "compact" }
    Feed { id: graphics; running: true; mode: "gpuSummary" }

    function showMetric(metric, up = false) {
        if (selected === metric && (metric !== "net" || up === uploading)) {
            selected = ""
            popup.source = ""
            return
        }
        if (selected === "net" && metric === "net") {
            popup.item.sortBy(up)
            return
        }
        selected = metric
        uploading = up
        loadPopup()
    }
    function loadPopup() {
        body.contentY = 0
        popup.source = ""
        if (selected) popup.setSource("../ui/ResourcePopup.qml", {mode: selected, opened: true})
    }
    function updateMock() {
        controls.configure(settings.profiles[profile.currentIndex],
                           settings.scenarios[scenario.currentIndex], dual ? device.currentIndex : 0)
    }
    Component.onCompleted: loadPopup()

    component Caption: Text {
        color: "#252932"
        font.pixelSize: 14
        verticalAlignment: Text.AlignVCenter
    }
    component Choice: C.ComboBox {
        Layout.preferredHeight: 29
        font.pixelSize: 14
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 10
            spacing: 8
            Caption { text: "PanelScope"; font.bold: true; font.pixelSize: 18; color: "#294c97" }
            Caption {
                text: ({cpu:"CPU", ram:"内存", net:"网络", gpu:"GPU", all:"全部组件"})[settings.widget]
            }
            Caption { text: settings.simulated ? "模拟数据" : "本机数据"; color: "#784118"; font.bold: true }
            Item { Layout.fillWidth: true }
            Caption { text: "面板高度" }
            C.SpinBox {
                id: panelSize
                from: 24; to: 56; value: settings.panelHeight
                Layout.preferredWidth: 98
                Layout.preferredHeight: 29
            }
            Caption { text: "px" }
            Choice {
                id: theme
                model: ["经典浅色", "深色面板"]
                currentIndex: settings.dark ? 1 : 0
                Layout.preferredWidth: 127
            }
        }
        RowLayout {
            visible: settings.simulated && (settings.widget === "gpu" || settings.widget === "all")
            Layout.fillWidth: true
            Layout.leftMargin: 10
            Layout.rightMargin: 10
            Layout.bottomMargin: 10
            spacing: 8
            Caption { text: window.dual ? "主卡" : "显卡" }
            Choice {
                id: profile
                objectName: "profile"
                model: ["AMD", "NVIDIA", "Intel"]
                currentIndex: settings.profiles.indexOf(settings.profile)
                Layout.preferredWidth: 122
                onActivated: window.updateMock()
            }
            Caption { text: "场景" }
            Choice {
                id: scenario
                objectName: "scenario"
                model: ["动态负载", "核心满载", "显存占满", "缺失传感器", "驱动不可用", "双显卡"]
                currentIndex: settings.scenarios.indexOf(settings.scenario)
                Layout.preferredWidth: 148
                onActivated: window.updateMock()
            }
            Choice {
                id: device
                objectName: "device"
                visible: window.dual
                model: ["1 · " + profile.currentText, profile.currentIndex === 2 ? "2 · AMD" : "2 · Intel"]
                currentIndex: settings.device
                Layout.preferredWidth: 125
                onActivated: window.updateMock()
            }
            Item { Layout.fillWidth: true }
            Caption { text: "每秒刷新"; color: "#595959" }
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#999" }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: panelSize.value + 4
            color: window.dark ? "#2e333b" : "#e6e6e6"
            Row {
                id: strip
                objectName: "strip"
                anchors.centerIn: parent
                height: panelSize.value
                spacing: 4
                GpuTrend {
                    visible: settings.widget === "all" || settings.widget === "gpu"
                    height: strip.height
                    foreground: window.ink
                    sample: graphics.snapshot
                    expanded: window.selected === "gpu"
                    onToggleRequested: window.showMetric("gpu")
                }
                Repeater {
                    model: ["cpu", "ram"]
                    SystemFace {
                        required property string modelData
                        visible: settings.widget === "all" || settings.widget === modelData
                        height: strip.height
                        foreground: window.ink
                        mode: modelData
                        sample: compact.snapshot
                        expanded: window.selected === modelData
                        onToggleRequested: window.showMetric(modelData)
                    }
                }
                NetworkSpeed {
                    visible: settings.widget === "all" || settings.widget === "net"
                    height: strip.height
                    foreground: window.ink
                    sample: compact.snapshot
                    expanded: window.selected === "net"
                    onDirectionRequested: up => window.showMetric("net", up)
                }
            }
        }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "white" }
        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: "#777" }
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: window.dark ? "#1f242b" : "#bec8d5"
            Flickable {
                id: body
                anchors.fill: parent
                clip: true
                contentHeight: popup.height + 14
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar {}
                Rectangle {
                    visible: !!popup.item
                    color: "#626c78"
                    x: popup.x-1; y: popup.y
                    width: popup.width+2; height: popup.height+1
                }
                Loader {
                    id: popup
                    objectName: "popup"
                    x: Math.floor((body.width-width)/2)
                    onLoaded: {
                        item.sortBy(window.uploading)
                        item.extra = settings.expand
                    }
                }
                Connections {
                    target: popup.item
                    function onUploadChanged() { window.uploading = popup.item.upload }
                }
            }
            Text {
                anchors.centerIn: parent
                visible: !window.selected
                text: "点击上方组件查看详情"
                color: window.ink
            }
        }
        Caption {
            Layout.margins: 8
            text: window.selected ? "点击顶栏切换组件，点击进程组展开 PID。"
                                  : "点击顶栏中的组件或网速箭头打开详情。"
        }
    }
}
