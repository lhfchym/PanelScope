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
    property bool sortUpload: false
    Feed {
        id: summary
        mode: root.mode === "gpu" ? "gpuSummary" : "compact"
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
        if (mode === "net") return "↓ "+Rank.bytes(info.down)+"/s　↑ "+Rank.bytes(info.up)+"/s"
        return Number.isFinite(info[mode]) ? info[mode].toFixed(1)+"%" : "—"
    }
    preferredRepresentation: compactRepresentation
    compactRepresentation: mode === "gpu" ? gpuFace : mode === "net" ? networkFace : ringFace
    Component {
        id: gpuFace
        GpuTrend {
            sample: root.info
            expanded: root.expanded
            onToggleRequested: open => root.expanded = open
            onMonitorRequested: launch.connectSource("plasma-systemmonitor")
        }
    }
    Component {
        id: ringFace
        UsageRing {
            value: root.info[root.mode] ?? -1
            expanded: root.expanded
            onToggleRequested: open => root.expanded = open
            onMonitorRequested: launch.connectSource("plasma-systemmonitor")
        }
    }
    Component {
        id: networkFace
        NetworkSpeed {
            sample: root.info
            expanded: root.expanded
            onMonitorRequested: launch.connectSource("plasma-systemmonitor")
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
