import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.kde.kquickcontrols as KQuickControls
import ".."

KCM.SimpleKCM {
    id: page
    property string cfg_gpuDevice: ""
    property alias cfg_gpuStyle: style.currentIndex
    property alias cfg_gpuReadout: readout.checked
    property alias cfg_gpuPercent: percent.checked
    property string cfg_coreColor: "#4464ac"
    property string cfg_vramColor: "#89501d"
    property alias cfg_showEngines: engines.checked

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
        Controls.CheckBox {
            id: readout
            enabled: style.currentIndex !== 2
            text: "在折线图右侧显示读数"
        }
        Controls.CheckBox {
            id: percent
            enabled: readout.enabled && readout.checked
            text: "显存显示为百分比"
        }
        KQuickControls.ColorButton {
            Kirigami.FormData.label: "核心颜色"
            color: page.cfg_coreColor
            dialogTitle: "核心颜色"
            showAlphaChannel: false
            onAccepted: color => page.cfg_coreColor = color.toString()
        }
        KQuickControls.ColorButton {
            Kirigami.FormData.label: "显存颜色"
            color: page.cfg_vramColor
            dialogTitle: "显存颜色"
            showAlphaChannel: false
            onAccepted: color => page.cfg_vramColor = color.toString()
        }
        GpuTrend {
            Kirigami.FormData.label: "顶栏预览"
            enabled: false
            height: 30
            style: page.cfg_gpuStyle
            showReadout: page.cfg_gpuReadout
            memoryPercent: page.cfg_gpuPercent
            coreColor: page.cfg_coreColor
            vramColor: page.cfg_vramColor
            sample: ({usage: 42, used: 6*1073741824, total: 16*1073741824,
                      history: Array.from({length:25}, (_,i) => [42+27*Math.sin(i*.65),37.5+6*Math.sin(i*.26)])})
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
