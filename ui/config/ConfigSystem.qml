import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import ".."
import "../Readouts.js" as Readouts

KCM.SimpleKCM {
    id: page
    required property bool cpu
    property alias cfg_systemStyle: style.currentIndex
    property alias cfg_readoutLayout: layoutChoice.currentIndex
    property int cfg_primaryReading: 0
    property int cfg_secondaryReading: 1
    property alias cfg_alertColors: alerts.checked
    property int cfg_warningLevel: 80
    property int cfg_criticalLevel: 95

    property alias ringTemperature: temperature.checked
    property alias ringMemory: unit.currentIndex
    property alias processBasis: basis.currentIndex
    readonly property bool graph: cfg_systemStyle !== 0
    readonly property var readings: Readouts.choices(cpu)

    component Threshold: Controls.SpinBox {
        editable: true
        textFromValue: value => value+"%"
        valueFromText: text => parseInt(text, 10)
    }

    Kirigami.FormLayout {
        Controls.ComboBox {
            id: style
            Kirigami.FormData.label: "顶栏样式"
            model: ["圆环", "折线图", "单柱"]
        }
        Controls.ComboBox {
            id: layoutChoice
            visible: page.graph
            Kirigami.FormData.label: "读数布局"
            model: ["仅图形", "单行大字", "名称＋大字", "上下双行"]
        }
        Controls.ComboBox {
            id: primary
            visible: page.graph && page.cfg_readoutLayout > 0
            Kirigami.FormData.label: "主读数"
            model: page.cpu ? page.readings.slice(0, 2) : page.readings
            currentIndex: page.cfg_primaryReading
            onActivated: index => {
                if (page.cfg_secondaryReading === index)
                    page.cfg_secondaryReading = page.cfg_primaryReading
                page.cfg_primaryReading = index
            }
        }
        Controls.ComboBox {
            id: secondary
            visible: page.graph && page.cfg_readoutLayout === 3
            Kirigami.FormData.label: "副读数"
            readonly property var choices: [0, 1, 2].filter(i => i !== page.cfg_primaryReading)
            model: choices.map(i => page.readings[i])
            currentIndex: choices.indexOf(Readouts.second(page.cfg_primaryReading, page.cfg_secondaryReading))
            onActivated: index => page.cfg_secondaryReading = choices[index]
        }
        Controls.CheckBox {
            id: temperature
            visible: page.cpu && !page.graph
            text: "在圆环旁显示 CPU 温度"
        }
        Controls.ComboBox {
            id: unit
            visible: !page.cpu && !page.graph
            Kirigami.FormData.label: "圆环读数"
            model: ["使用百分比", "已用容量"]
        }
        SystemFace {
            Kirigami.FormData.label: "顶栏预览"
            height: 30
            mode: page.cpu ? "cpu" : "ram"
            style: page.cfg_systemStyle
            readoutLayout: page.cfg_readoutLayout
            primaryReading: page.cfg_primaryReading
            secondaryReading: page.cfg_secondaryReading
            alertColors: page.cfg_alertColors
            warningLevel: page.cfg_warningLevel
            criticalLevel: page.cfg_criticalLevel
            temperature: page.cpu && page.ringTemperature
            capacity: !page.cpu && page.ringMemory === 1
            sample: ({cpu: 38, temp: 61, ghz: 3.74, ram: 54, used: 17.3*1073741824, available: 14.7*1073741824,
                      history: Array.from({length:25}, (_,i) => [page.cpu ? 38+29*Math.sin((i-24)*.8)
                                                                          : 54+9*Math.sin((i-24)*.3)])})
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.CheckBox {
            id: alerts
            Kirigami.FormData.label: "高负载提示"
            text: "根据使用率改变图形颜色"
        }
        Threshold {
            visible: alerts.checked
            Kirigami.FormData.label: "橙色提醒"
            from: 1
            to: page.cfg_criticalLevel-1
            value: page.cfg_warningLevel
            onValueModified: page.cfg_warningLevel = value
        }
        Threshold {
            visible: alerts.checked
            Kirigami.FormData.label: "红色提醒"
            from: page.cfg_warningLevel+1
            to: 100
            value: page.cfg_criticalLevel
            onValueModified: page.cfg_criticalLevel = value
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: basis
            visible: page.cpu
            Kirigami.FormData.label: "进程 CPU 占用"
            model: ["整机为 100%", "单个逻辑处理器为 100%"]
        }
        Controls.Label {
            opacity: .75
            text: !page.cpu ? "已用容量按总内存减去可用内存计算。\n“余”表示可用容量，图形表示使用率。"
                : basis.currentIndex === 1 ? "多线程进程可超过 100%。\n顶栏仍显示整机使用率。"
                : "所有逻辑处理器满载时合计为 100%。"
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.Button {
            text: "恢复本页默认值"
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
