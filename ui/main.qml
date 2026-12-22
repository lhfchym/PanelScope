// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "i18n"
import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Plasma5Support
import "Rank.js" as Rank
import "Readouts.js" as Readouts

PlasmoidItem {
    id: root
    readonly property string metric: Plasmoid.pluginName.split(".").pop()
    readonly property string mode: ({cpu:"cpu", memory:"ram", network:"net", gpu:"gpu"})[metric] || "cpu"
    readonly property var info: summary.failed ? ({}) : summary.snapshot
    readonly property var prefs: Plasmoid.configuration
    readonly property int refreshMs: [500, 1000, 2000, 5000][prefs.refreshChoice] ?? 1000
    readonly property string deviceSuffix: {
        if (mode === "gpu" && prefs.gpuDevice) return ":" + prefs.gpuDevice
        if (mode === "net") {
            if (prefs.interfaceName) return ":if:" + prefs.interfaceName
            if (prefs.includeVirtual) return ":all"
        }
        return ""
    }
    property bool sortUpload: false
    readonly property bool verticalPanel: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property bool systemWidget: mode === "cpu" || mode === "ram"
    readonly property bool graph: systemWidget && prefs.systemStyle !== 0
    readonly property bool frequency: mode === "cpu" && graph && prefs.readoutLayout === 3 && prefs.secondaryReading === 2

    Component.onCompleted: {
        // A negative layout only exists on an installation upgraded from the old schema.
        if (mode === "gpu" && prefs.readoutLayout < 0) {
            prefs.secondaryReading = prefs.gpuPercent ? 1 : 2
            prefs.readoutLayout = prefs.gpuReadout ? 3 : 0
        }
        if (systemWidget && prefs.readoutLayout < 0) {
            if (mode === "ram" && prefs.memoryUnit === 1) {
                prefs.primaryReading = 1
                prefs.secondaryReading = 0
            }
            prefs.readoutLayout = Readouts.legacyLayout(prefs.systemStyle, mode === "cpu" && prefs.showTemperature)
        }
    }

    function middleClick() {
        if (prefs.middleClick === 0) launch.connectSource("plasma-systemmonitor")
        else if (prefs.middleClick === 1) expanded = !expanded
    }
    Feed {
        id: summary
        refreshMs: root.refreshMs
        mode: {
            if (root.mode === "gpu") {
                const p = root.prefs
                const extra = Readouts.gpuNeedsSensors(p.gpuStyle, p.readoutLayout, p.primaryReading, p.secondaryReading)
                return (extra ? "gpuSummarySensors" : "gpuSummary") + root.deviceSuffix
            }
            if (root.mode === "net") return root.deviceSuffix ? "netSummary" + root.deviceSuffix : "compact"
            if (root.frequency) return "cpuSummary:frequency"
            if (root.graph || (root.mode === "cpu" ? root.prefs.showTemperature : root.prefs.memoryUnit === 1))
                return root.mode + "Summary"
            return "compact"
        }
        running: true
    }
    toolTipMainText: root.mode === "gpu" && info.name ? "GPU · " + info.name : Plasmoid.title
    toolTipSubText: {
        if (summary.failed) return Tr.i18n("Monitoring service unavailable")
        if (mode === "gpu") {
            if (info.unavailable) return Tr.issue(info.issue) || Tr.i18n("GPU data unavailable")
            const ids = prefs.gpuStyle === 2 || !prefs.readoutLayout ? [] : [prefs.primaryReading]
            if (ids.length && prefs.readoutLayout === 3) ids.push(prefs.secondaryReading)
            const missing = ids.filter(id => Readouts.gpuText(id, info) === "—")
            return !info.name ? Tr.i18n("Waiting for GPU data") :
                Tr.i18n("Core ")+Readouts.gpuText(0, info)+"　"+(info.shared ? Tr.i18n("Shared memory ") : Tr.i18n("VRAM "))+Rank.bytes(info.used)+(info.total ? " / "+Rank.bytes(info.total) : "")
                +(info.total && Number.isFinite(info.used) ? " ("+Math.round(info.used*100/info.total)+"%)" : "")
                +(Number.isFinite(info.temp) ? "　"+info.temp+" °C" : "")
                +(Number.isFinite(info.watts) ? "　"+info.watts+" W" : "")
                +(info.estimated ? "\n"+Tr.i18n("Estimate from visible GPU clients") : "")
                +(missing.length ? "\n"+Tr.i18n("Unavailable readings: %1",
                    missing.map(id => Readouts.gpuChoices()[id]).join(", ")) : "")
        }
        if (mode === "net") {
            if (info.unavailable) return Tr.i18n("Selected interface unavailable")
            return "↓ "+Rank.rate(info.down, prefs.rateUnit, prefs.digits)
                +"　↑ "+Rank.rate(info.up, prefs.rateUnit, prefs.digits)
        }
        if (!Number.isFinite(info[mode])) return "—"
        const percent = info[mode].toFixed(1)+"%"
        if (mode === "ram" && (graph || prefs.memoryUnit === 1))
            return percent+"  "+Tr.i18n("Used %1", Rank.bytes(info.used))+(graph ? "  "+Tr.i18n("Available %1", Rank.bytes(info.available)) : "")
        if (mode === "cpu" && (graph || prefs.showTemperature)) {
            const needsTemp = graph ? prefs.readoutLayout > 0 && (prefs.primaryReading === 1 ||
                (prefs.readoutLayout === 3 && prefs.secondaryReading === 1)) : prefs.showTemperature
            return percent+(Number.isFinite(info.temp) ? "　"+info.temp+" °C" : "")
                        +(frequency && info.ghz ? "　"+info.ghz.toFixed(2)+" GHz" : "")
                        +(needsTemp && !Number.isFinite(info.temp) ? "\n"+Tr.i18n("Temperature sensor unavailable") : "")
                        +(frequency && !info.ghz ? "\n"+Tr.i18n("Clock unavailable") : "")
        }
        return percent
    }
    preferredRepresentation: compactRepresentation
    compactRepresentation: mode === "gpu" ? gpuFace : mode === "net" ? networkFace : systemFace
    Component {
        id: gpuFace
        GpuTrend {
            style: root.prefs.gpuStyle
            readoutLayout: root.prefs.readoutLayout
            primaryReading: root.prefs.primaryReading
            secondaryReading: root.prefs.secondaryReading
            coreAlerts: root.prefs.coreAlerts
            coreWarningLevel: root.prefs.coreWarningLevel
            coreCriticalLevel: root.prefs.coreCriticalLevel
            vramAlerts: root.prefs.vramAlerts
            vramWarningLevel: root.prefs.vramWarningLevel
            vramCriticalLevel: root.prefs.vramCriticalLevel
            coreColor: root.prefs.coreColor
            vramColor: root.prefs.vramColor
            vertical: root.verticalPanel
            sample: root.info
            expanded: root.expanded
            onToggleRequested: open => root.expanded = open
            onMonitorRequested: root.middleClick()
        }
    }
    Component {
        id: systemFace
        SystemFace {
            mode: root.mode
            vertical: root.verticalPanel
            sample: root.info
            style: root.prefs.systemStyle
            readoutLayout: root.prefs.readoutLayout
            primaryReading: root.prefs.primaryReading
            secondaryReading: root.prefs.secondaryReading
            alertColors: root.prefs.alertColors
            warningLevel: root.prefs.warningLevel
            criticalLevel: root.prefs.criticalLevel
            capacity: root.mode === "ram" && root.prefs.memoryUnit === 1
            temperature: root.mode === "cpu" && root.prefs.showTemperature
            expanded: root.expanded
            onToggleRequested: open => root.expanded = open
            onMonitorRequested: root.middleClick()
        }
    }
    Component {
        id: networkFace
        NetworkSpeed {
            rateUnit: root.prefs.rateUnit
            digits: root.prefs.digits
            uploadFirst: root.prefs.uploadFirst
            twoRows: root.prefs.twoRows
            vertical: root.verticalPanel
            sample: root.info
            expanded: root.expanded
            onMonitorRequested: root.middleClick()
            onDirectionRequested: (up, wasOpen) => {
                if (wasOpen && root.sortUpload === up) {
                    root.expanded = false
                    return
                }
                root.sortUpload = up
                if (root.fullRepresentationItem) root.fullRepresentationItem.sortBy(up)
                root.expanded = true
            }
        }
    }
    fullRepresentation: ResourcePopup {
        availableHeight: Containment.availableScreenRect.height || Screen.height
        query: root.mode + root.deviceSuffix
        perCore: cpu && root.prefs.cpuBasis === 1
        rateUnit: net ? root.prefs.rateUnit : 0
        digits: net ? root.prefs.digits : 1
        defaultPeriod: net ? root.prefs.defaultPeriod : 0
        showEngines: !gpu || root.prefs.showEngines
        firstColor: gpu ? Readouts.alertColor(root.prefs.coreColor, d.usage, root.prefs.coreAlerts,
            root.prefs.coreWarningLevel, root.prefs.coreCriticalLevel) : "#4464ac"
        secondColor: gpu ? Readouts.alertColor(root.prefs.vramColor, Readouts.vramPercent(d), root.prefs.vramAlerts,
            root.prefs.vramWarningLevel, root.prefs.vramCriticalLevel) : "#89501d"
        refreshMs: root.refreshMs
        historySeconds: [15, 30, 60][root.prefs.historyChoice] ?? 60
        limit: [5, 10, 15][root.prefs.rankChoice] ?? 5
        merge: root.prefs.mergeProcesses
        freeze: root.prefs.freezeRanking
        mode: root.mode
        opened: root.expanded && visible
        onOpenedChanged: if (opened && net) sortBy(root.sortUpload)
        onUploadChanged: if (net && opened) root.sortUpload = upload
        Component.onCompleted: if (net) sortBy(root.sortUpload)
    }
    Plasma5Support.DataSource {
        id: launch
        engine: "executable"
        onNewData: (source, data) => disconnectSource(source)
    }
    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: Tr.i18n("Open System Monitor…")
            icon.name: "utilities-system-monitor"
            onTriggered: launch.connectSource("plasma-systemmonitor")
        }
    ]
}
