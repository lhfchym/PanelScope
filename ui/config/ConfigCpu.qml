import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import ".."

KCM.SimpleKCM {
    id: page
    property alias cfg_systemStyle: style.currentIndex
    property alias cfg_showTemperature: temperature.checked
    property alias cfg_cpuBasis: basis.currentIndex

    Kirigami.FormLayout {
        Controls.ComboBox {
            id: style
            Kirigami.FormData.label: "顶栏样式"
            model: ["圆环", "折线图", "单柱"]
        }
        Controls.CheckBox {
            id: temperature
            text: page.cfg_systemStyle === 2 ? "悬停时显示 CPU 温度" : "在顶栏显示 CPU 温度"
        }
        SystemFace {
            Kirigami.FormData.label: "顶栏预览"
            height: 30
            mode: "cpu"
            style: page.cfg_systemStyle
            temperature: page.cfg_showTemperature
            sample: ({cpu: 32, temp: 54,
                      history: Array.from({length:25}, (_,i) => [32+24*Math.sin((i-24)*.8)])})
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: basis
            Kirigami.FormData.label: "进程 CPU 占用"
            model: ["整机为 100%", "单个逻辑处理器为 100%"]
        }
        Controls.Label {
            text: basis.currentIndex === 1
                ? "多线程进程可超过 100%。\n顶栏仍显示整机使用率。"
                : "所有逻辑处理器满载时合计为 100%。"
            opacity: .75
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.Button {
            text: "恢复本页默认值"
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
