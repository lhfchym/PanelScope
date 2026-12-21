// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "../i18n"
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
            Kirigami.FormData.label: Tr.i18n("Refresh interval")
            model: [Tr.i18n("0.5 s"), Tr.i18n("1 s"), Tr.i18n("2 s"), Tr.i18n("5 s")]
        }
        Controls.ComboBox {
            id: history
            Kirigami.FormData.label: Tr.i18n("Chart history")
            model: [Tr.i18n("15 s"), Tr.i18n("30 s"), Tr.i18n("60 s")]
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: ranking
            Kirigami.FormData.label: Tr.i18n("Process ranking")
            model: [Tr.i18n("Top 5"), Tr.i18n("Top 10"), Tr.i18n("Top 15")]
        }
        Controls.CheckBox { id: merge; text: Tr.i18n("Group processes by name") }
        Controls.CheckBox { id: freeze; text: Tr.i18n("Freeze ranking on hover") }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: middle
            Kirigami.FormData.label: Tr.i18n("Middle click")
            model: [Tr.i18n("Open System Monitor"), Tr.i18n("Toggle details"), Tr.i18n("Do nothing")]
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.Button {
            text: Tr.i18n("Restore page defaults")
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
