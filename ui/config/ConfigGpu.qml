// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "../i18n"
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
            Kirigami.FormData.label: Tr.i18n("Device")
            query: "gpuDevices"
            automatic: Tr.i18n("Automatic GPU selection")
            selected: page.cfg_gpuDevice
            onPicked: key => page.cfg_gpuDevice = key
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: style
            Kirigami.FormData.label: Tr.i18n("Panel style")
            model: [Tr.i18n("Dual chart"), Tr.i18n("Core chart"), Tr.i18n("Core ring")]
        }
        Controls.ComboBox {
            id: layoutChoice
            visible: page.graph
            Kirigami.FormData.label: Tr.i18n("Reading layout")
            model: Readouts.layouts()
        }
        ReadingChoice {
            id: primary
            visible: page.graph && page.cfg_readoutLayout > 0
            Kirigami.FormData.label: Tr.i18n("Primary reading")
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
            Kirigami.FormData.label: Tr.i18n("Secondary reading")
            readings: page.readings
            exclude: page.cfg_primaryReading
            selected: Readouts.second(page.cfg_primaryReading, page.cfg_secondaryReading)
            onPicked: metric => page.cfg_secondaryReading = metric
        }
        RowLayout {
            Kirigami.FormData.label: Tr.i18n("Graph colors")
            Controls.Label { text: Tr.i18n("Core") }
            KQuickControls.ColorButton {
                color: page.cfg_coreColor
                dialogTitle: Tr.i18n("Core color")
                Accessible.name: dialogTitle
                showAlphaChannel: false
                onAccepted: color => page.cfg_coreColor = color.toString()
            }
            Controls.Label { text: Tr.i18n("VRAM"); Layout.leftMargin: 8 }
            KQuickControls.ColorButton {
                color: page.cfg_vramColor
                dialogTitle: Tr.i18n("VRAM color")
                Accessible.name: dialogTitle
                showAlphaChannel: false
                onAccepted: color => page.cfg_vramColor = color.toString()
            }
        }
        GpuTrend {
            Kirigami.FormData.label: Tr.i18n("Panel preview")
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
            Kirigami.FormData.label: Tr.i18n("Core usage alerts")
        }
        LoadAlert {
            id: vram
            Kirigami.FormData.label: Tr.i18n("VRAM usage alerts")
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.CheckBox {
            id: engines
            Kirigami.FormData.label: Tr.i18n("GPU details")
            text: Tr.i18n("Show individual GPU engines")
        }
        Controls.Button {
            text: Tr.i18n("Restore page defaults")
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
