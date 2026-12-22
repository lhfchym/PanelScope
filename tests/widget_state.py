# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Offscreen state transitions in the real shared QML controls."""
from pathlib import Path

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlComponent, QQmlEngine

from tools.preview import preload_ki18n


def load(engine, file):
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(Path(file).resolve())))
    assert component.isReady(), component.errorString()
    return component


def thresholds(engine):
    component = load(engine, "ui/config/LoadAlert.qml")
    for reverse in (False, True):
        row = component.create()
        fields = [item for item in row.children() if item.property("value") is not None]
        for warning, critical in ((20, 25), (80, 95), (98, 99), (1, 2), (99, 100), (80, 95)):
            updates = [("warningLevel", warning), ("criticalLevel", critical)]
            for key, value in reversed(updates) if reverse else updates:
                row.setProperty(key, value)
            QGuiApplication.processEvents()
            assert [item.property("value") for item in fields] == [warning, critical]
            assert [row.property(key) for key, _ in updates] == [warning, critical]
    print("Alert controls match settings in either assignment order")


def ranking(engine):
    component = load(engine, "ui/ResourcePopup.qml")
    panel = component.createWithInitialProperties({"mode": "net", "opened": False})
    feed = next(item for item in panel.children() if item.property("mode") == "net"
                and item.property("snapshot") is not None)
    for failure in ({"issue": "helper-failed", "error": True}, {"unavailable": True},
                    {"issue": "gpu-details", "ready": False}, None):
        feed.setProperty("snapshot", {"rows": [["old", 1, 10, 20]]})
        panel.setProperty("hold", ["old"])
        panel.setProperty("expandedName", "old")
        if failure is None:
            feed.setProperty("failed", True)
        else:
            feed.setProperty("snapshot", dict(failure, rows=[]))
        assert panel.property("sourceFailed")
        assert panel.property("rows").toVariant() == []
        assert panel.property("hold").toVariant() == []
        assert not panel.property("expandedName")
        feed.setProperty("failed", False)
        feed.setProperty("snapshot", {"rows": [["new", 2, 10, 20]]})
        assert panel.property("rows").toVariant()[0]["name"] == "new"
    panel.setProperty("hold", ["new"])
    panel.setProperty("expandedName", "new")
    panel.setProperty("query", "net:if:eth0")
    assert not panel.property("hold").toVariant() and not panel.property("expandedName")
    print("Errors and device switches clear frozen rankings")
    for mode in ("cpu", "ram"):
        panel.setProperty("mode", mode)
        panel.setProperty("hold", ["A", "B"])
        panel.setProperty("expandedName", "B")
        for rows, peak in (([["A", 1, 50, 0], ["B", 2, 1, 0]], 50),
                           ([["A", 1, 1, 0], ["B", 2, 20, 0], ["B", 3, 30, 0]], 50),
                           ([["B", 2, 0.25, 0], ["C", 4, 70, 0]], 0.25), ([], 0)):
            feed.setProperty("snapshot", {"rows": rows})
            assert panel.property("relativePeak") == peak
        panel.setProperty("hold", [])
        panel.setProperty("expandedName", "")
    print("Frozen CPU and memory rankings use the largest displayed group")
    panel.setProperty("mode", "cpu")
    for ids, values, busiest in (([0, 2], [0, 100], 2), ([1, 2], [None, 0], 2),
                                 ([2], [None], -1), ([], [20, 80], 1)):
        feed.setProperty("snapshot", {"cores": values, "coreIds": ids})
        assert panel.property("busiestId") == busiest
    print("Sparse and newly online CPU labels passed")


if __name__ == "__main__":
    app = QGuiApplication([])
    preload_ki18n()
    engine = QQmlEngine()
    thresholds(engine)
    ranking(engine)
