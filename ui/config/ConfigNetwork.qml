import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import ".."

KCM.SimpleKCM {
    id: page
    property string cfg_interfaceName: ""
    property alias cfg_includeVirtual: virtuals.checked
    property alias cfg_rateUnit: unit.currentIndex
    property alias cfg_digits: precision.currentIndex
    property alias cfg_twoRows: stacked.checked
    property alias cfg_uploadFirst: reverse.checked
    property alias cfg_defaultPeriod: period.currentIndex

    Kirigami.FormLayout {
        DevicePicker {
            Kirigami.FormData.label: "统计网卡"
            query: "netDevices"
            automatic: "汇总所有物理网卡" + (virtuals.checked ? "和虚拟网卡" : "")
            selected: page.cfg_interfaceName
            onPicked: key => page.cfg_interfaceName = key
        }
        Controls.CheckBox {
            id: virtuals
            enabled: !page.cfg_interfaceName
            text: "汇总时计入虚拟网卡"
        }
        Controls.Label {
            text: (virtuals.enabled && virtuals.checked ? "桥接流量可能重复计算。\n" : "")
                  + "网卡选择影响网速、曲线和累计流量。\n进程排行始终统计整机。"
            opacity: .75
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: unit
            Kirigami.FormData.label: "网速单位"
            model: ["自动（字节）", "KiB/s", "MiB/s", "Mbit/s"]
        }
        Controls.ComboBox {
            id: precision
            Kirigami.FormData.label: "小数位数"
            model: ["0", "1", "2"]
        }
        Controls.CheckBox { id: reverse; Kirigami.FormData.label: "顶栏排列"; text: "上传在前" }
        Controls.CheckBox { id: stacked; text: "分两行显示" }
        NetworkSpeed {
            Kirigami.FormData.label: "顶栏预览"
            height: 30
            rateUnit: page.cfg_rateUnit
            digits: page.cfg_digits
            uploadFirst: page.cfg_uploadFirst
            twoRows: page.cfg_twoRows
            sample: ({down: 64410, up: 11878})
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: period
            Kirigami.FormData.label: "默认累计流量"
            model: ["本次开机", "今日", "本月"]
        }
        Controls.Button {
            text: "恢复本页默认值"
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
