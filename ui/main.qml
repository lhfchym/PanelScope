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
        mode: root.mode === "gpu" ? "gpuSummary" + root.deviceSuffix :
              root.mode === "net" && root.deviceSuffix ? "netSummary" + root.deviceSuffix : "compact"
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
        return Number.isFinite(info[mode]) ? info[mode].toFixed(1)+"%" : "—"
    }
    preferredRepresentation: compactRepresentation
    compactRepresentation: mode === "gpu" ? gpuFace : mode === "net" ? networkFace : ringFace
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
        id: ringFace
        UsageRing {
            value: root.info[root.mode] ?? -1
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
