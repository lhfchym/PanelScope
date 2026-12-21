// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "../i18n"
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
            Kirigami.FormData.label: Tr.i18n("Interface")
            query: "netDevices"
            automatic: virtuals.checked ? Tr.i18n("All physical and virtual interfaces") : Tr.i18n("All physical interfaces")
            selected: page.cfg_interfaceName
            onPicked: key => page.cfg_interfaceName = key
        }
        Controls.CheckBox {
            id: virtuals
            enabled: !page.cfg_interfaceName
            text: Tr.i18n("Include virtual interfaces in totals")
        }
        Controls.Label {
            text: (virtuals.enabled && virtuals.checked ? Tr.i18n("Bridged traffic may be counted twice.")+"\n" : "")
                  + Tr.i18n("The interface sets rates, graphs and totals.\nProcess rankings cover the whole system.")
            opacity: .75
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: unit
            Kirigami.FormData.label: Tr.i18n("Rate units")
            model: [Tr.i18n("Automatic (bytes)"), "KiB/s", "MiB/s", "Mbit/s"]
        }
        Controls.ComboBox {
            id: precision
            Kirigami.FormData.label: Tr.i18n("Decimal places")
            model: ["0", "1", "2"]
        }
        Controls.CheckBox { id: reverse; Kirigami.FormData.label: Tr.i18n("Panel order"); text: Tr.i18n("Upload first") }
        Controls.CheckBox { id: stacked; text: Tr.i18n("Use two rows") }
        NetworkSpeed {
            Kirigami.FormData.label: Tr.i18n("Panel preview")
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
            Kirigami.FormData.label: Tr.i18n("Default totals")
            model: [Tr.i18n("Since boot"), Tr.i18n("Today"), Tr.i18n("This month")]
        }
        Controls.Button {
            text: Tr.i18n("Restore page defaults")
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
