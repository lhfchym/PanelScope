// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.kde.plasma.workspace.dbus as DBus
import "../i18n"

KCM.SimpleKCM {
    id: page
    required property string widget
    required property var defaults
    property bool busy: false
    property string message: ""
    property bool error: false

    function values() {
        const result = {}
        for (const key of Object.keys(defaults)) result[key] = page["cfg_"+key]
        return result
    }
    function stage(settings) {
        for (const key of Object.keys(defaults)) page["cfg_"+key] = settings[key]
    }
    function finish(text, failed) {
        busy = false
        message = text
        error = failed
    }
    function transfer(action, url) {
        if (busy) return
        busy = true
        const disconnected = () => finish(Tr.i18n("The service could not handle the request."), true)
        DBus.SessionBus.asyncCall({
            service: "org.panelscope.Monitor", path: "/Panel", iface: "org.panelscope.Monitor",
            member: "SettingsFile", arguments: [String(action), String(widget), String(url),
                action === "export" ? JSON.stringify(values()) : ""]
        }, reply => {
            const data = JSON.parse(reply.value)
            if (data.saved) return finish(Tr.i18n("Settings exported."), false)
            if (data.settings) {
                stage(data.settings)
                return finish(Tr.i18n("Settings imported. Click Apply to save."), false)
            }
            const reasons = {
                exists: Tr.i18n("Choose a new file name. Existing files are preserved."),
                path: Tr.i18n("Choose a local .panelscope.json file you own."),
                widget: Tr.i18n("Choose a settings file for this widget type."),
                invalid: Tr.i18n("Invalid settings or unsupported file version.")
            }
            finish(reasons[data.error] || Tr.i18n("Could not access the settings file."), true)
        }, disconnected)
    }

    Dialogs.FileDialog {
        id: picker
        nameFilters: [Tr.i18n("PanelScope settings (*.panelscope.json)")]
        defaultSuffix: "panelscope.json"
        options: Dialogs.FileDialog.DontConfirmOverwrite
        onAccepted: page.transfer(fileMode === Dialogs.FileDialog.SaveFile ? "export" : "import", selectedFile)
    }
    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: Tr.i18n("Only this widget is affected. Files include device selection, display and general settings.")
            + "\n" + Tr.i18n("Traffic history and process information are excluded.")
            + "\n" + Tr.i18n("Use a new file ending in .panelscope.json.")
        }
        RowLayout {
            enabled: !page.busy
            Controls.Button {
                icon.name: "document-export"
                text: Tr.i18n("Export settings…")
                onClicked: {
                    picker.fileMode = Dialogs.FileDialog.SaveFile
                    picker.open()
                }
            }
            Controls.Button {
                icon.name: "document-import"
                text: Tr.i18n("Import settings…")
                onClicked: {
                    picker.fileMode = Dialogs.FileDialog.OpenFile
                    picker.open()
                }
            }
        }
        Kirigami.Separator { Layout.fillWidth: true }
        Controls.Button {
            icon.name: "edit-undo"
            enabled: !page.busy
            text: Tr.i18n("Restore all defaults")
            onClicked: {
                page.stage(page.defaults)
                page.finish(Tr.i18n("Defaults restored. Click Apply to save."), false)
            }
        }
        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: page.error ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.textColor
            text: page.busy ? Tr.i18n("Reading or writing settings…") : page.message
        }
    }
}
