// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick

ConfigSystem {
    id: page
    cpu: true
    property alias cfg_showTemperature: page.ringTemperature
    property alias cfg_cpuBasis: page.processBasis
}
