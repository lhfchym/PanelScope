// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import "../i18n"
import QtQuick
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import ".."

Controls.ComboBox {
    id: picker
    required property string query
    required property string selected
    required property string automatic
    signal picked(string key)
    implicitWidth: Kirigami.Units.gridUnit * 18
    textRole: "label"
    valueRole: "key"
    model: {
        const choices = [{key: "", label: automatic}, ...(catalog.snapshot.devices || []).map(o =>
            o.virtual ? {key: o.key, label: Tr.i18n("%1 (virtual)", o.label)}
                : o.experimental ? {key: o.key, label: Tr.i18n("%1 (experimental)", o.label)} : o)]
        if (selected && !choices.some(o => o.key === selected))
            choices.push({key: selected, label: Tr.i18n("%1 (unavailable)", selected)})
        return choices
    }
    currentIndex: Math.max(0, model.findIndex(o => o.key === selected))
    onActivated: index => picked(model[index].key)
    Feed { id: catalog; mode: picker.query; running: !picker.down; interval: 5000 }
}
