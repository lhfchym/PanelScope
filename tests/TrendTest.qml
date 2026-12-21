// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import "../ui"

GpuTrend {
    id: root
    property int launches: 0
    property int samples: 0
    onToggleRequested: open => expanded=open
    onMonitorRequested: launches++
    Feed {
        id: feed
        running: testMode==="trend-live"
        mode: "gpuSummary"
        onSnapshotChanged: root.samples++
    }
    sample: testMode==="trend-live" ? feed.snapshot : ({
        usage: 0, used: 0,
        history: Array.from({length:25}, (_,i) => [i===12 ? 100 : 0, 70])
    })
    function sharedSample() {
        sample={usage:100,estimated:true,shared:true,used:1023*1024*1024,history:[[100]]}
    }
    function advance() {
        sample={usage:100,used:15.6*1073741824,history:history.slice(1).concat([[100,97.5]])}
    }
}
