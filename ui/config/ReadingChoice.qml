// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Controls as Controls

Controls.ComboBox {
    id: picker
    required property var readings
    required property int selected
    property int exclude: -1
    signal picked(int metric)
    readonly property var choices: readings.map((_, i) => i).filter(i => i !== exclude)
    model: choices.map(i => picker.readings[i])
    currentIndex: choices.indexOf(selected)
    onActivated: index => picked(choices[index])
}
