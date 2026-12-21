import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import ".."

KCM.SimpleKCM {
    id: page
    property alias cfg_systemStyle: style.currentIndex
    property alias cfg_memoryUnit: unit.currentIndex

    Kirigami.FormLayout {
        Controls.ComboBox {
            id: style
            Kirigami.FormData.label: "顶栏样式"
            model: ["圆环", "折线图", "单柱"]
        }
        Controls.ComboBox {
            id: unit
            Kirigami.FormData.label: page.cfg_systemStyle === 2 ? "悬停读数" : "内存读数"
            model: ["使用百分比", "已用容量"]
        }
        SystemFace {
            Kirigami.FormData.label: "顶栏预览"
            height: 30
            mode: "ram"
            style: page.cfg_systemStyle
            capacity: page.cfg_memoryUnit === 1
            sample: ({ram: 43.75, used: 14*1073741824,
                      history: Array.from({length:25}, (_,i) => [43.75+9*Math.sin((i-24)*.3)])})
        }
        Controls.Label {
            opacity: .75
            text: "已用容量按总内存减去可用内存计算。\n图形始终表示使用比例。"
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.Button {
            text: "恢复本页默认值"
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
