// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "i18n"
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import "Rank.js" as Rank

Rectangle {
    id: panel
    required property string mode
    property string query: mode
    property bool perCore: false
    property bool showEngines: true
    property color firstColor: "#4464ac"
    property color secondColor: "#89501d"
    property bool opened: visible
    property int refreshMs: 1000
    property int historySeconds: 60
    property int limit: 5
    property bool merge: true
    property bool freeze: true
    onMergeChanged: { hold = []; expandedName = "" }
    onFreezeChanged: hold = []
    onLimitChanged: hold = []
    property bool upload: false
    property bool extra: false
    property int rateUnit: 0
    property int digits: 1
    property int defaultPeriod: 0
    onDefaultPeriodChanged: period = defaultPeriod
    property int period: defaultPeriod
    property string expandedName: ""
    property var hold: []
    readonly property bool net: mode === "net"
    readonly property bool cpu: mode === "cpu"
    readonly property bool gpu: mode === "gpu"
    readonly property bool sortable: net || gpu
    readonly property var d: feed.snapshot
    readonly property bool sourceFailed: feed.failed || !!d.unavailable || !!d.error || !!d.issue
    function resetRanking() {
        hold = []
        expandedName = ""
    }
    onSourceFailedChanged: if (sourceFailed) resetRanking()
    onQueryChanged: resetRanking()
    readonly property var rows: sourceFailed ? [] : Rank.group(d.rows || [], sortable && upload, hold, expandedName, gpu, limit, merge)
    readonly property bool showUnattributed: net && !sourceFailed
        && (d.unattributed?.[0] > 0 || d.unattributed?.[1] > 0)
    readonly property real relativePeak: sortable ? 0 : rows.reduce((peak, r) => r.pid ? peak : Math.max(peak, r.a), 0)
    readonly property var totals: [d.totals,d.today,d.month][period] || [undefined,undefined]
    readonly property var cores: d.cores || []
    readonly property int busiest: cores.indexOf(Math.max(...cores.filter(Number.isFinite)))
    function coreId(index) { return d.coreIds?.[index] ?? index }
    readonly property int busiestId: busiest < 0 ? -1 : coreId(busiest)
    readonly property int px: Math.max(13,metrics.height * .73)
    readonly property int rh: Math.max(22,metrics.height+4)
    readonly property int col: Math.floor((width-20)*.26)
    readonly property int first: width-20-col*2
    readonly property int baseWidth: Math.max(352,Math.ceil(px*27.5))
    property int availableHeight: Screen.height
    readonly property int targetHeight: Math.min(Math.ceil(body.height+14), Math.max(1, availableHeight-32))
    property bool dark: Kirigami.Theme.backgroundColor.hslLightness < .45
    readonly property color paper: dark ? "#232932" : "#ffffff"
    readonly property color textInk: dark ? "#edf0f4" : "#252932"
    readonly property color edge: dark ? "#575e69" : "#ffffff"
    readonly property color lineOne: dark ? Qt.tint(firstColor, "#76ffffff") : firstColor
    readonly property color lineTwo: dark ? Qt.tint(secondColor, "#76ffffff") : secondColor
    color: dark ? "#343b46" : "#e6e6e6"
    implicitWidth: baseWidth
    implicitHeight: targetHeight
    Layout.minimumWidth: baseWidth
    Layout.preferredWidth: baseWidth
    Layout.maximumWidth: baseWidth
    Layout.minimumHeight: targetHeight
    Layout.preferredHeight: targetHeight
    Layout.maximumHeight: targetHeight
    FontMetrics { id: metrics; font: Kirigami.Theme.defaultFont }
    Feed { id: feed; mode: panel.query; running: panel.opened; refreshMs: panel.refreshMs; detail: true }
    onOpenedChanged: {
        if (viewport) viewport.contentY = 0
        if (opened && net) period = defaultPeriod
        if (opened && list) list.positionViewAtBeginning()
        resetRanking()
        extra = false
    }
    function sortBy(up) {
        hold = []
        upload = up
    }
    function linkText() {
        if (d.unavailable) return "—"
        if (!d.nic) return Tr.i18n("No physical interface")
        if (!d.connected) return Tr.i18n("Disconnected")
        if (!d.speed) return Tr.i18n("Unknown")
        return (d.speed>=1000 ? (d.speed/1000)+" Gbps" : d.speed+" Mbps")
            + (d.duplex==="full" ? " · "+Tr.i18n("Full duplex") : d.duplex==="half" ? " · "+Tr.i18n("Half duplex") : "")
    }
    function unit(value,suffix) {
        return Number.isFinite(value) ? value+" "+suffix : "—"
    }
    function gpuPercent(v) {
        if (!Number.isFinite(v)) return "—"
        return v>0 && v<0.1 ? "<0.1%" : v.toFixed(1)+"%"
    }
    component Label: Text {
        color: panel.textInk
        font.family: Kirigami.Theme.defaultFont.family
        font.pixelSize: panel.px
        verticalAlignment: Text.AlignVCenter
        textFormat: Text.PlainText
        renderType: Text.NativeRendering
        elide: Text.ElideRight
    }
    component Pair: Item {
        property alias title: left.text
        property alias value: right.text
        property alias ink: right.color
        width: parent.width
        height: panel.rh
        Label { id: left; height: parent.height; width: parent.width-right.width-4 }
        Label { id: right; height: parent.height; anchors.right: parent.right; font.bold:true }
    }
    component TableValue: Label {
        property bool second: false
        height:parent.height
        x:panel.first + (second ? panel.col : 0)
        width:panel.col-8
        horizontalAlignment:Text.AlignRight
        fontSizeMode:Text.HorizontalFit
        minimumPixelSize:10
    }
    component Heading: Rectangle {
        id: hd
        property string caption
        property int index
        property bool selected: panel.sortable && index>0 && (panel.upload ? index===2 : index===1)
        height: panel.rh+2
        width: index===0 ? panel.first : panel.col
        gradient: Gradient {
            GradientStop { position:0; color:hd.selected ? "#5475ba" : mouse.containsMouse ? panel.edge : panel.dark ? "#505763" : "#f5f5f5" }
            GradientStop { position:1; color:hd.selected ? "#3c5da5" : panel.dark ? "#363c46" : "#d8d8d8" }
        }
        Rectangle { height: 1; width: parent.width; color: hd.selected ? "#90a5d5" : panel.edge }
        Rectangle { height: parent.height; width: 1; color: "#999"; anchors.right:parent.right }
        Rectangle { height: 1; width:parent.width; color:"#999"; anchors.bottom:parent.bottom }
        Label {
            anchors.fill:parent
            anchors.leftMargin:6
            anchors.rightMargin:8
            text:hd.caption+(hd.selected ? " ▾" : "")
            color:hd.selected ? "white" : panel.textInk
            horizontalAlignment:hd.index ? Text.AlignRight : Text.AlignLeft
        }
        MouseArea {
            id:mouse
            enabled:panel.sortable && hd.index>0
            anchors.fill:parent
            hoverEnabled:true
            onClicked:panel.sortBy(hd.index===2)
        }
    }
    Flickable {
        id: viewport
        objectName: "detailViewport"
        anchors.fill: parent
        contentHeight: Math.ceil(body.height+14)
        contentWidth: width
        clip: true
        interactive: contentHeight > height
        boundsBehavior: Flickable.StopAtBounds
        onContentHeightChanged: if (contentY + height > contentHeight) contentY = Math.max(0, contentHeight-height)
        Controls.ScrollBar.vertical: Controls.ScrollBar {
            width: 7
            policy: viewport.interactive ? Controls.ScrollBar.AlwaysOn : Controls.ScrollBar.AlwaysOff
        }
    }
    Column {
        id:body
        parent: viewport.contentItem
        width:panel.width-20
        x:10
        y:7
        Item {
            width:parent.width
            height:panel.rh*2+6
            Kirigami.Icon {
                source: panel.net ? "network-wired" : panel.gpu ? "video-display"
                      : panel.cpu ? "utilities-system-monitor" : "memory"
                width:32; height:32
                x:2
                anchors.verticalCenter:parent.verticalCenter
            }
            Column {
                x:44; width:parent.width-44
                Row {
                    width:parent.width
                    spacing:10
                    Label {
                        id:heading
                        width:Math.min(implicitWidth, parent.width-parent.spacing)
                        height: panel.rh
                        font.pixelSize:panel.px+2
                        text:panel.gpu ? "GPU" : panel.net ? Tr.i18n("Network usage") : panel.cpu ? Tr.i18n("CPU usage") : Tr.i18n("Memory usage")
                        color:panel.textInk
                    }
                    Label {
                        objectName:"deviceTitle"
                        width:Math.max(0, parent.width-heading.width-parent.spacing)
                        height:panel.rh; font.bold:true
                        text:panel.gpu ? (d.name || "") : panel.net ? (d.count>1 ? Tr.i18n("%1 and others (%2 total)", d.nic, d.count) : d.nic || "")
                            : panel.cpu ? Tr.i18n("Logical CPUs %1", cores.length) : Tr.i18n("Total %1", Rank.bytes(d.total))
                        HoverHandler { id:titleHover }
                        Controls.ToolTip.visible: truncated && titleHover.hovered
                        Controls.ToolTip.delay: 500
                        Controls.ToolTip.text: text
                    }
                }
                Row {
                    spacing:12
                    Label {
                        height:panel.rh; font.bold:true
                        color:panel.sortable ? (panel.dark ? panel.lineOne : Qt.darker(panel.firstColor, 1.16)) : panel.textInk
                        text:feed.failed ? Tr.i18n("Monitoring service unavailable") : !d.history ? Tr.i18n("Loading…") :
                            panel.gpu ? (d.unavailable ? Tr.i18n("GPU data unavailable") : Tr.i18n("Core ")+(Number.isFinite(d.usage) ? (d.estimated ? "≈" : "")+d.usage+"%" : "—")) :
                            panel.net ? (d.unavailable ? Tr.i18n("Selected interface unavailable") : "↓ "+Rank.rate(d.rates[0], rateUnit, digits)) :
                            panel.cpu ? d.usage.toFixed(1)+"%" : Tr.i18n("%1 used", Rank.bytes(d.used))
                    }
                    Label {
                        height:panel.rh
                        color:panel.sortable ? (panel.dark ? panel.lineTwo : Qt.darker(panel.secondColor, 1.12)) : panel.textInk
                        font.bold:panel.sortable
                        text:!d.history || feed.failed || d.unavailable ? "" :
                            panel.gpu ? (d.shared ? Tr.i18n("Shared memory ") : Tr.i18n("VRAM "))+(d.estimated && Number.isFinite(d.used) ? "≈" : "")+Rank.bytes(d.used)+(d.total ? " / "+Rank.bytes(d.total) : "") :
                            panel.net ? "↑ "+Rank.rate(d.rates[1], rateUnit, digits)
                            : panel.cpu ? (d.ghz ? d.ghz.toFixed(2)+" GHz" : "")+(d.temp ? "   "+d.temp+" °C" : "")
                            : Tr.i18n("%1 available", Rank.bytes(d.available))
                    }
                }
            }
        }
        Trend { dark:panel.dark; primary:panel.lineOne; secondary:panel.lineTwo; width:parent.width; history:(d.history || []).slice(-panel.historySeconds); span:panel.historySeconds; network:panel.net; cpu:panel.cpu }
        Item {
            height:panel.rh-2; width:parent.width
            Label { text:Tr.i18n("%1 s ago", panel.historySeconds); font.pixelSize:panel.px-2 }
            Label { text:Tr.i18n("Now"); font.pixelSize:panel.px-2; anchors.right:parent.right }
        }
        Rectangle {
            id: listBox
            width:parent.width
            height:head.height+list.height+unattributedRow.height+2
            color:panel.paper
            Row {
                id:head
                Heading { index:0; caption:panel.net ? Tr.i18n("Processes (%1)", Rank.rateUnit(panel.rateUnit)) : Tr.i18n("Process") }
                Heading { index:1; caption:panel.gpu ? "GPU" : panel.net ? Tr.i18n("Download") : panel.cpu ? (panel.perCore ? Tr.i18n("Per core") : Tr.i18n("Total CPU")) : Tr.i18n("Private") }
                Heading { index:2; caption:panel.gpu ? (d.shared ? Tr.i18n("Shared") : Tr.i18n("VRAM")) : panel.net ? Tr.i18n("Upload") : Tr.i18n("Relative") }
            }
            ListView {
                id:list
                objectName:"processRanking"
                y:head.height
                width:parent.width
                height:panel.rh*Math.min(12,Math.max(panel.showUnattributed ? 4 : 5,panel.rows.length))
                clip:true
                boundsBehavior:Flickable.StopAtBounds
                model:panel.rows.length
                Controls.ScrollBar.vertical: Controls.ScrollBar { width:6; policy: list.contentHeight>list.height ? Controls.ScrollBar.AsNeeded : Controls.ScrollBar.AlwaysOff }
                // A delegate can take the hover grab on press. Keep the
                // order stable while the pointer is still on that row.
                HoverHandler { id:rankingHover }
                readonly property bool pointerInside: rankingHover.hovered
                    || contentItem.children.some(item => item.hot === true)
                onPointerInsideChanged: panel.hold = pointerInside && panel.freeze && !panel.sourceFailed
                    && (!panel.gpu || d.ready) ? panel.rows.filter(r=>!r.pid).map(r=>r.key) : []
                Label {
                    objectName:"rankingStatus"
                    anchors.centerIn:parent
                    visible:!panel.rows.length || feed.failed
                    width: parent.width-12
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    text:feed.failed ? Tr.i18n("Check panelscope.service") : d.issue ? Tr.issue(d.issue) : d.error ? Tr.i18n("Process network statistics unavailable") :
                        panel.showUnattributed ? Tr.i18n("No identified processes") :
                        panel.net ? (d.unavailable ? Tr.i18n("Selected interface unavailable") : Tr.i18n("Waiting for process traffic…")) : panel.gpu && d.history && d.ready ? Tr.i18n("No GPU processes visible") : Tr.i18n("Sampling…")
                }
                delegate: Rectangle {
                    id:row
                    required property int index
                    readonly property var r: panel.rows[index] || {name:"",a:0,b:0,children:[]}
                    readonly property int count:r.children?.length || 0
                    readonly property bool hot:mouse.containsMouse
                    width:list.width
                    height:panel.rh
                    color:hot ? "#4464ac" : r.pid ? panel.color : panel.paper
                    Rectangle {
                        x:6; width:11; height:11
                        anchors.verticalCenter:parent.verticalCenter
                        visible:row.count>1 || panel.expandedName===row.r.name
                        border.color:"#777"
                        color:panel.paper
                        Label { anchors.centerIn:parent; text:panel.expandedName===row.r.name ? "−" : "+"; font.pixelSize:11 }
                    }
                    Label {
                        height:parent.height; x:row.r.pid ? 34 : 22
                        width:panel.first-x-2
                        color:row.hot ? "white" : panel.textInk
                        text:row.r.name+(row.r.processId ? "  ["+row.r.processId+"]" : "")+(row.count>1 ? "  ×"+row.count : "")
                    }
                    TableValue {
                        color:row.hot ? "white" : panel.textInk
                        text:panel.gpu ? (d.ready ? panel.gpuPercent(row.r.a) : "—")
                            : panel.net ? Rank.rate(row.r.a, panel.rateUnit, panel.digits, true)
                            : panel.cpu ? Rank.cpuPercent(row.r.a, panel.cores.length, panel.perCore) : Rank.bytes(row.r.a)
                    }
                    TableValue {
                        visible:panel.sortable
                        second:true
                        color:row.hot ? "white" : panel.textInk
                        text:panel.gpu ? Rank.bytes(row.r.b) : Rank.rate(row.r.b, panel.rateUnit, panel.digits, true)
                    }
                    Rectangle {
                        visible:!panel.sortable
                        x:panel.first+panel.col+6; width:panel.col-14; height:12
                        anchors.verticalCenter:parent.verticalCenter
                        color:panel.color; border.color:"#999"
                        Rectangle {
                            x:1; y:1; height:10
                            width:panel.relativePeak ? Math.min(1,row.r.a/panel.relativePeak)*(parent.width-2) : 0
                            gradient: Gradient {
                                GradientStop {position:0; color:"#94a9d2"}
                                GradientStop {position:1; color:"#3c5894"}
                            }
                        }
                    }
                    MouseArea {
                        id:mouse
                        anchors.fill:parent
                        hoverEnabled:true
                        onClicked: {
                            if (row.r.pid) return
                            if (panel.expandedName===row.r.name) panel.expandedName=""
                            else panel.expandedName=row.count>1 ? row.r.name : ""
                        }
                        Controls.ToolTip.visible:containsMouse && !row.r.pid && row.r.name.length>0
                        Controls.ToolTip.delay:600
                        Controls.ToolTip.text:row.r.name+(row.r.children?.length===1 ? "  PID "+row.r.children[0].pid : row.r.children?.length>1 ? "  "+Tr.i18n("Click to see individual processes") : "")
                    }
                }
            }
            Rectangle {
                id:unattributedRow
                objectName:"unattributedRow"
                visible:panel.showUnattributed
                y:list.y+list.height
                height:panel.showUnattributed ? panel.rh : 0
                width:parent.width
                color:panel.color
                Rectangle { width:parent.width; height:1; color:"#999" }
                Label {
                    x:6; width:panel.first-x-2; height:parent.height
                    text:Tr.i18n("Unattributed")
                }
                TableValue { text:Rank.rate(d.unattributed?.[0], panel.rateUnit, panel.digits, true) }
                TableValue { second:true; text:Rank.rate(d.unattributed?.[1], panel.rateUnit, panel.digits, true) }
                HoverHandler { id:unattributedHover }
                Controls.ToolTip.visible:unattributedHover.hovered
                Controls.ToolTip.delay:500
                Controls.ToolTip.text:Tr.i18n("System-wide traffic that could not be matched to a process.")
            }
            Rectangle { anchors.fill:parent; border.color:"#959595"; color:"transparent" }
        }
        Item { width:1; height:5 }
        Pair {
            title:panel.gpu ? Tr.i18n("Core / hotspot") : panel.net ? Tr.i18n("Link speed") : panel.cpu ? Tr.i18n("Busiest CPU") : Tr.i18n("Swap")
            value:panel.gpu ? panel.unit(d.temp,"°C")+"   /   "+panel.unit(d.hot,"°C")
                : panel.net ? panel.linkText() : panel.cpu ? (busiest<0 ? "—" : "CPU "+busiestId+" · "+cores[busiest]+"%")
                : Rank.bytes(d.swapped)+" / "+Rank.bytes(d.swap)
            ink:panel.net && d.speed>0 && d.speed<=100 ? (panel.dark ? "#ffb365" : "#9c5100") : panel.textInk
        }
        Pair {
            title:panel.gpu ? Tr.i18n("Power / fan") : panel.net ? [Tr.i18n("Since boot"),Tr.i18n("Today"),Tr.i18n("This month")][period]+" ▾  "+Rank.bytes(totals[0]+totals[1])
                : panel.cpu ? Tr.i18n("Load · 1 / 5 / 15 min") : Tr.i18n("Cache")
            value:panel.gpu ? panel.unit(d.watts,"W")+"   /   "+panel.unit(d.fan,"RPM")
                : panel.net ? "↓ "+Rank.bytes(totals[0])+"   ↑ "+Rank.bytes(totals[1])
                : panel.cpu ? (d.load || []).map(v=>v.toFixed(2)).join("    ") : Rank.bytes(d.cache)
            MouseArea {
                anchors.fill:parent
                enabled:panel.net
                hoverEnabled:true
                onClicked:panel.period=(panel.period+1)%3
                Controls.ToolTip.visible:containsMouse
                Controls.ToolTip.delay:500
                Controls.ToolTip.text:Tr.i18n("Click to switch between boot, daily and monthly totals. Daily and monthly counts start with the first sample.")
            }
        }
        Rectangle { width:parent.width; height:1; color:"#aaa" }
        Rectangle { width:parent.width; height:1; color:panel.edge }
        Rectangle {
            width:parent.width; height:panel.rh+2
            color:more.containsMouse ? "#4464ac" : "transparent"
            Label {
                x:3; height:parent.height
                color:more.containsMouse ? "white" : panel.textInk
                text:(panel.extra ? "▾  " : "▸  ")+(panel.net ? Tr.i18n("Virtual interfaces (%1)", Object.keys(d.virtual || {}).length)
                    : panel.gpu ? (panel.showEngines ? Tr.i18n("GPU engines and details") : Tr.i18n("GPU details")) : panel.cpu ? Tr.i18n("Per-core usage") : Tr.i18n("Memory details"))
            }
            MouseArea { id:more; anchors.fill:parent; hoverEnabled:true; onClicked:panel.extra=!panel.extra }
        }
        Repeater {
            model:!panel.extra || panel.cpu || panel.gpu ? [] : panel.net ? Object.keys(d.virtual || {}) : [Tr.i18n("Free memory"),Tr.i18n("Shared")]
            Pair {
                required property string modelData
                required property int index
                title:modelData
                value:!panel.net ? Rank.bytes(index===0 ? d.free : d.shared)
                    : "↓ "+Rank.bytes(d.virtual?.[modelData]?.[0])+"   ↑ "+Rank.bytes(d.virtual?.[modelData]?.[1])
            }
        }
        Column {
            visible:panel.gpu && panel.extra
            width:parent.width
            Repeater {
                model:panel.showEngines && panel.gpu && panel.extra ? (d.engines || []).length : 0
                Item {
                    required property int index
                    readonly property var engine:panel.d.engines?.[index] || ["",null]
                    width:body.width; height:panel.rh
                    Label { text:Tr.engine(parent.engine[0]); height:parent.height }
                    Rectangle {
                        x:panel.px*8; width:parent.width-x-panel.px*5; height:12
                        anchors.verticalCenter:parent.verticalCenter
                        color:panel.paper; border.color:"#999"
                        Rectangle {
                            x:1; y:1; height:10
                            width:(parent.width-2)*(parent.parent.engine[1] || 0)/100
                            gradient: Gradient {
                                GradientStop {position:0; color:"#94a9d2"}
                                GradientStop {position:1; color:"#3c5894"}
                            }
                        }
                    }
                    Label {
                        anchors.right:parent.right; height:parent.height
                        text:panel.gpuPercent(parent.engine[1]); font.bold:true
                    }
                }
            }
            Rectangle { width:parent.width; height:1; color:"#aaa" }
            Rectangle { width:parent.width; height:1; color:panel.edge }
            Pair { title:Tr.i18n("Core / VRAM clocks"); value:panel.unit(d.coreMHz,"MHz")+"   /   "+panel.unit(d.memMHz,"MHz") }
            Pair { title:Tr.i18n("VRAM temperature"); value:panel.unit(d.memTemp,"°C") }
            Pair { title:Tr.i18n("Power limit"); value:panel.unit(d.cap,"W") }
        }
        Grid {
            width:parent.width; columns:4
            visible:panel.extra && panel.cpu
            Repeater {
                model:panel.extra && panel.cpu ? panel.cores.length : 0
                Label {
                    required property int index
                    width:body.width/4; height:panel.rh
                    text:"#"+panel.coreId(index)+"  "+(Number.isFinite(panel.cores[index])
                        ? Math.round(panel.cores[index])+"%" : "—")
                    color:panel.busiest===index ? (panel.dark ? "#a3c4ff" : "#314f96") : panel.textInk
                    font.bold:panel.busiest===index
                }
            }
        }
    }
}
