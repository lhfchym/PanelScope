// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import "../ui"
ResourcePopup {
    mode:testMode.split(":")[0]
    opened:true
    Timer {
        running:testMode.includes(":")
        interval:1600
        onTriggered:{
            extra=true
            if (testMode.includes(":group")) expandedName=rows.find(g=>g.children.length>1)?.name || ""
        }
    }
}
