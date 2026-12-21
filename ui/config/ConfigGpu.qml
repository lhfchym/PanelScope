import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.kde.kquickcontrols as KQuickControls
import ".."
import "../Readouts.js" as Readouts

KCM.SimpleKCM {
    id: page
    property string cfg_gpuDevice: ""
    property alias cfg_gpuStyle: style.currentIndex
    property alias cfg_readoutLayout: layoutChoice.currentIndex
    property int cfg_primaryReading: 0
    property int cfg_secondaryReading: 2
    // Retained in KConfig for upgrading widgets from the previous schema.
    property bool cfg_gpuReadout: true
    property bool cfg_gpuPercent: false
    property string cfg_coreColor: "#4464ac"
    property string cfg_vramColor: "#89501d"
    property alias cfg_coreAlerts: core.active
    property alias cfg_coreWarningLevel: core.warningLevel
    property alias cfg_coreCriticalLevel: core.criticalLevel
    property alias cfg_vramAlerts: vram.active
    property alias cfg_vramWarningLevel: vram.warningLevel
    property alias cfg_vramCriticalLevel: vram.criticalLevel
    property alias cfg_showEngines: engines.checked
    readonly property bool graph: cfg_gpuStyle !== 2
    readonly property var readings: Readouts.gpuChoices()

    Kirigami.FormLayout {
        DevicePicker {
            Kirigami.FormData.label: "监控设备"
            query: "gpuDevices"
            automatic: "自动选择显卡"
            selected: page.cfg_gpuDevice
            onPicked: key => page.cfg_gpuDevice = key
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: style
            Kirigami.FormData.label: "顶栏样式"
            model: ["双折线", "核心折线", "核心圆环"]
        }
        Controls.ComboBox {
            id: layoutChoice
            visible: page.graph
            Kirigami.FormData.label: "读数布局"
            model: Readouts.layouts()
        }
        ReadingChoice {
            id: primary
            visible: page.graph && page.cfg_readoutLayout > 0
            Kirigami.FormData.label: "主读数"
            readings: page.readings
            selected: page.cfg_primaryReading
            onPicked: metric => {
                if (page.cfg_secondaryReading === metric)
                    page.cfg_secondaryReading = page.cfg_primaryReading
                page.cfg_primaryReading = metric
            }
        }
        ReadingChoice {
            id: secondary
            visible: page.graph && page.cfg_readoutLayout === 3
            Kirigami.FormData.label: "副读数"
            readings: page.readings
            exclude: page.cfg_primaryReading
            selected: Readouts.second(page.cfg_primaryReading, page.cfg_secondaryReading)
            onPicked: metric => page.cfg_secondaryReading = metric
        }
        RowLayout {
            Kirigami.FormData.label: "图形颜色"
            Controls.Label { text: "核心" }
            KQuickControls.ColorButton {
                color: page.cfg_coreColor
                dialogTitle: "核心颜色"
                Accessible.name: dialogTitle
                showAlphaChannel: false
                onAccepted: color => page.cfg_coreColor = color.toString()
            }
            Controls.Label { text: "显存"; Layout.leftMargin: 8 }
            KQuickControls.ColorButton {
                color: page.cfg_vramColor
                dialogTitle: "显存颜色"
                Accessible.name: dialogTitle
                showAlphaChannel: false
                onAccepted: color => page.cfg_vramColor = color.toString()
            }
        }
        GpuTrend {
            Kirigami.FormData.label: "顶栏预览"
            height: 30
            style: page.cfg_gpuStyle
            readoutLayout: page.cfg_readoutLayout
            primaryReading: page.cfg_primaryReading
            secondaryReading: page.cfg_secondaryReading
            coreColor: page.cfg_coreColor
            vramColor: page.cfg_vramColor
            coreAlerts: page.cfg_coreAlerts
            coreWarningLevel: page.cfg_coreWarningLevel
            coreCriticalLevel: page.cfg_coreCriticalLevel
            vramAlerts: page.cfg_vramAlerts
            vramWarningLevel: page.cfg_vramWarningLevel
            vramCriticalLevel: page.cfg_vramCriticalLevel
            sample: ({usage: 72, used: 7.6*1073741824, total: 16*1073741824,
                      temp: 65, hot: 78, watts: 186, coreMHz: 2380, fan: 1460,
                      history: Array.from({length:25}, (_,i) => [65+24*Math.sin((i-24)*.65)+7*Math.cos((i-24)*1.8),
                                                               47.5+6*Math.sin((i-24)*.26)])})
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        LoadAlert {
            id: core
            Kirigami.FormData.label: "核心使用率告警"
        }
        LoadAlert {
            id: vram
            Kirigami.FormData.label: "显存使用率告警"
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.CheckBox {
            id: engines
            Kirigami.FormData.label: "显卡明细"
            text: "显示各引擎使用率"
        }
        Controls.Button {
            text: "恢复本页默认值"
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
