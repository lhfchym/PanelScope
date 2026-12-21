// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.kde.plasma.workspace.dbus as DBus
import "../i18n"

KCM.SimpleKCM {
    id: page
    property bool pending: false
    property bool failed: false
    property bool copied: false
    function generate() {
        if (pending) return
        pending = true
        copied = false
        failed = false
        report.text = ""
        DBus.SessionBus.asyncCall({
            service: "org.panelscope.Monitor", path: "/Panel",
            iface: "org.panelscope.Monitor", member: "Diagnostics", arguments: []
        }, reply => {
            report.text = reply.value
            pending = false
        }, () => {
            pending = false
            failed = true
        })
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: Tr.i18n("Includes software versions, dependency checks and error counts from the last 100 service log entries.")
                + "\n" + Tr.i18n("No raw logs, names, paths, network addresses or process data. Nothing is uploaded.")
        }
        RowLayout {
            Controls.Button {
                icon.name: "view-refresh"
                text: page.pending ? Tr.i18n("Generating report…") : Tr.i18n("Generate report")
                enabled: !page.pending
                onClicked: page.generate()
            }
            Controls.Button {
                icon.name: "edit-copy"
                text: Tr.i18n("Copy report")
                enabled: report.length > 0
                onClicked: {
                    report.selectAll()
                    report.copy()
                    report.deselect()
                    page.copied = true
                }
            }
        }
        Controls.ScrollView {
            Layout.fillWidth: true
            Layout.preferredHeight: Kirigami.Units.gridUnit * 14
            Controls.TextArea {
                id: report
                readOnly: true
                selectByMouse: true
                textFormat: TextEdit.PlainText
                font.family: Kirigami.Theme.fixedWidthFont.family
            }
        }
        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: page.failed ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.textColor
            text: page.failed ? Tr.i18n("Cannot reach the collector. Run ./dev.sh diagnose from the checkout.")
                : page.copied ? Tr.i18n("Report copied.") : Tr.i18n("Review the report before sharing it.")
        }
    }
}
