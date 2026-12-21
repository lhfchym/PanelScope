import QtQuick
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Plasma5Support
import "Rank.js" as Rank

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

    function middleClick() {
        if (prefs.middleClick === 0) launch.connectSource("plasma-systemmonitor")
        else if (prefs.middleClick === 1) expanded = !expanded
    }
    Feed {
        id: summary
        refreshMs: root.refreshMs
        mode: {
            if (root.mode === "gpu") return "gpuSummary" + root.deviceSuffix
            if (root.mode === "net") return root.deviceSuffix ? "netSummary" + root.deviceSuffix : "compact"
            if (root.prefs.systemStyle === 1 || (root.mode === "cpu" ? root.prefs.showTemperature : root.prefs.memoryUnit === 1))
                return root.mode + "Summary"
            return "compact"
        }
        running: true
    }
    toolTipMainText: root.mode === "gpu" && info.name ? "GPU · " + info.name : Plasmoid.title
    toolTipSubText: {
        if (summary.failed) return "采集服务暂不可用"
        if (mode === "gpu")
            return !Number.isFinite(info.usage) ? "正在等待显卡数据" :
                "核心 "+info.usage+"%　"+(info.shared ? "共享内存 " : "显存 ")+Rank.bytes(info.used)+" / "+Rank.bytes(info.total)
                +(info.total && Number.isFinite(info.used) ? " ("+Math.round(info.used*100/info.total)+"%)" : "")
                +(Number.isFinite(info.temp) ? "　"+info.temp+" °C" : "")
                +(Number.isFinite(info.watts) ? "　"+info.watts+" W" : "")
        if (mode === "net") {
            if (info.unavailable) return "所选网卡暂不可用"
            return "↓ "+Rank.rate(info.down, prefs.rateUnit, prefs.digits)
                +"　↑ "+Rank.rate(info.up, prefs.rateUnit, prefs.digits)
        }
        if (!Number.isFinite(info[mode])) return "—"
        const percent = info[mode].toFixed(1)+"%"
        if (mode === "ram" && prefs.memoryUnit === 1) return percent+"　"+Rank.bytes(info.used)+" 已用"
        if (mode === "cpu" && prefs.showTemperature && Number.isFinite(info.temp))
            return percent+"　"+info.temp+" °C"
        return percent
    }
    preferredRepresentation: compactRepresentation
    compactRepresentation: mode === "gpu" ? gpuFace : mode === "net" ? networkFace : systemFace
    Component {
        id: gpuFace
        GpuTrend {
            style: root.prefs.gpuStyle
            showReadout: root.prefs.gpuReadout
            memoryPercent: root.prefs.gpuPercent
            coreColor: root.prefs.coreColor
            vramColor: root.prefs.vramColor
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
            sample: root.info
            chart: root.prefs.systemStyle === 1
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
        query: root.mode + root.deviceSuffix
        perCore: cpu && root.prefs.cpuBasis === 1
        rateUnit: net ? root.prefs.rateUnit : 0
        digits: net ? root.prefs.digits : 1
        defaultPeriod: net ? root.prefs.defaultPeriod : 0
        showEngines: !gpu || root.prefs.showEngines
        firstColor: gpu ? root.prefs.coreColor : "#4464ac"
        secondColor: gpu ? root.prefs.vramColor : "#89501d"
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
            text: "打开系统监视器…"
            icon.name: "utilities-system-monitor"
            onTriggered: launch.connectSource("plasma-systemmonitor")
        }
    ]
}
