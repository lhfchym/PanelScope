import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: page
    property alias cfg_refreshChoice: refresh.currentIndex
    property alias cfg_historyChoice: history.currentIndex
    property alias cfg_rankChoice: ranking.currentIndex
    property alias cfg_mergeProcesses: merge.checked
    property alias cfg_freezeRanking: freeze.checked
    property alias cfg_middleClick: middle.currentIndex

    Kirigami.FormLayout {
        Controls.ComboBox {
            id: refresh
            Kirigami.FormData.label: "刷新间隔"
            model: ["0.5 秒", "1 秒", "2 秒", "5 秒"]
        }
        Controls.ComboBox {
            id: history
            Kirigami.FormData.label: "详情曲线时长"
            model: ["15 秒", "30 秒", "60 秒"]
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: ranking
            Kirigami.FormData.label: "进程排行"
            model: ["前 5 项", "前 10 项", "前 15 项"]
        }
        Controls.CheckBox { id: merge; text: "合并同名进程" }
        Controls.CheckBox { id: freeze; text: "鼠标悬停时固定排行顺序" }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: middle
            Kirigami.FormData.label: "中键点击"
            model: ["打开系统监视器", "展开或收起详情", "无操作"]
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.Button {
            text: "恢复本页默认值"
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
