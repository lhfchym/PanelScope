// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "../i18n"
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
    property alias cfg_alertColors: alerts.active
    property alias cfg_warningLevel: alerts.warningLevel
    property alias cfg_criticalLevel: alerts.criticalLevel

    property alias ringTemperature: temperature.checked
    property alias ringMemory: unit.currentIndex
    property alias processBasis: basis.currentIndex
    readonly property bool graph: cfg_systemStyle !== 0
    readonly property var readings: Readouts.choices(cpu)

    Kirigami.FormLayout {
        Controls.ComboBox {
            id: style
            Kirigami.FormData.label: Tr.i18n("Panel style")
            model: [Tr.i18n("Ring"), Tr.i18n("Line chart"), Tr.i18n("Bar")]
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
            readings: page.cpu ? page.readings.slice(0, 2) : page.readings
            selected: page.cfg_primaryReading
            onPicked: index => {
                if (page.cfg_secondaryReading === index)
                    page.cfg_secondaryReading = page.cfg_primaryReading
                page.cfg_primaryReading = index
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
        Controls.CheckBox {
            id: temperature
            visible: page.cpu && !page.graph
            text: Tr.i18n("Show CPU temperature beside the ring")
        }
        Controls.ComboBox {
            id: unit
            visible: !page.cpu && !page.graph
            Kirigami.FormData.label: Tr.i18n("Ring reading")
            model: [Tr.i18n("Usage percentage"), Tr.i18n("Used memory")]
        }
        SystemFace {
            Kirigami.FormData.label: Tr.i18n("Panel preview")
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
        LoadAlert {
            id: alerts
            Kirigami.FormData.label: Tr.i18n("Usage alerts")
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.ComboBox {
            id: basis
            visible: page.cpu
            Kirigami.FormData.label: Tr.i18n("Process CPU usage")
            model: [Tr.i18n("All CPUs = 100%"), Tr.i18n("One logical CPU = 100%")]
        }
        Controls.Label {
            opacity: .75
            text: !page.cpu ? Tr.i18n("Used memory is total minus available memory.\nF marks available memory. The graph shows usage.")
                : basis.currentIndex === 1 ? Tr.i18n("Multithreaded processes may exceed 100%.\nThe panel shows total CPU usage.")
                : Tr.i18n("All logical CPUs at full load add up to 100%.")
        }
        Kirigami.Separator { Kirigami.FormData.isSection: true }
        Controls.Button {
            text: Tr.i18n("Restore page defaults")
            icon.name: "edit-undo"
            onClicked: page.restoreDefaults()
        }
    }
}
