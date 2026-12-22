# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Offscreen state transitions in the real shared QML controls."""
from pathlib import Path

from PyQt6.QtCore import QObject, QPoint, QPointF, Qt, QUrl
from PyQt6.QtQuick import QQuickWindow
from PyQt6.QtTest import QTest
from PyQt6.QtGui import QFont, QGuiApplication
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


def unattributed_traffic(engine):
    panel = load(engine, "ui/ResourcePopup.qml").createWithInitialProperties(
        {"mode": "net", "opened": False, "limit": 5})
    feed = next(item for item in panel.children() if item.property("snapshot") is not None)
    footer = panel.findChild(QObject, "unattributedRow")
    status = panel.findChild(QObject, "rankingStatus")
    listing = panel.findChild(QObject, "processRanking")
    def values():
        return [item.property("text") for item in footer.childItems() if item.property("text")][-2:]

    rows = [[str(i), i, i*1024, (7-i)*1024] for i in range(1, 7)]
    feed.setProperty("snapshot", {"rows": rows, "unattributed": [1048576, 125000]})
    assert footer.isVisible() and footer.y() == listing.y() + listing.height()
    assert values() == ["1024.0", "122.1"]
    for up, first in ((False, "6"), (True, "1")):
        panel.setProperty("upload", up)
        groups = panel.property("rows").toVariant()
        assert len(groups) == 5 and groups[0]["name"] == first
        assert values() == ["1024.0", "122.1"]
    panel.setProperty("merge", False)
    panel.setProperty("rateUnit", 3)
    panel.setProperty("digits", 2)
    assert values() == ["8.39", "1.00"]
    feed.setProperty("snapshot", {"rows": [], "unattributed": [0, 125000]})
    assert status.isVisible() and footer.isVisible() and values() == ["0", "1.00"]
    only_unknown = status.property("text")
    feed.setProperty("snapshot", {"rows": [], "unattributed": [0, 0]})
    assert not footer.isVisible() and status.property("text") != only_unknown
    for empty in ({"rows": rows}, {"error": True, "unattributed": [10, 20]}, {"unavailable": True}):
        feed.setProperty("snapshot", empty)
        assert not footer.isVisible() and footer.height() == 0
    feed.setProperty("snapshot", {"unattributed": [42, 0]})
    assert footer.isVisible()
    panel.setProperty("query", "net:if:eth0")
    assert not footer.isVisible()
    print("Unattributed traffic stays separate from rankings and follows units, availability and scope changes")


def vertical_rates(engine):
    component = load(engine, "ui/NetworkSpeed.qml")
    speeds = component.createWithInitialProperties({"vertical": True})
    for width in (20, 24, 30, 46):
        speeds.setWidth(width)
        for unit in range(4):
            speeds.setProperty("rateUnit", unit)
            for precision in range(3):
                speeds.setProperty("digits", precision)
                for value in (1, 110000000, 125000000, 1250000000, 125000000000):
                    speeds.setProperty("sample", {"down": value, "up": value})
                    QGuiApplication.processEvents()
                    labels = [item for item in speeds.childItems() if item.property("text")]
                    assert len(labels) == 2
                    for label in labels:
                        text = label.property("text")
                        assert text.endswith("/s") and text.count("\n") == 2, text
                        assert label.property("contentWidth") <= width, (width, text, label.property("contentWidth"))
    print("Vertical rates fit at 20, 24, 30 and 46 pixels in all units and precisions")


def popup_height(engine):
    window = QQuickWindow()
    window.resize(500, 768)
    window.show()
    component = load(engine, "ui/ResourcePopup.qml")
    for mode in ("cpu", "net"):
        panel = component.createWithInitialProperties(
            {"mode": mode, "opened": False, "availableHeight": 700, "limit": 15})
        panel.setParentItem(window.contentItem())
        feed = next(item for item in panel.children() if item.property("snapshot") is not None)
        feed.setProperty("snapshot", {"cores": [50]*128, "virtual": {f"test{i}":[1,2] for i in range(20)},
                                      "rows": [[str(i), i+1, 10, 0] for i in range(15)]})
        panel.setProperty("extra", True)
        QTest.qWait(60)
        viewport = panel.findChild(QObject, "detailViewport")
        assert panel.height() <= 700 and viewport.property("interactive")
        bottom = viewport.property("contentHeight") - viewport.height()
        assert bottom > 0
        viewport.setProperty("contentY", bottom)
        assert viewport.property("atYEnd")
        panel.setProperty("extra", False)
        QTest.qWait(60)
        assert not viewport.property("interactive") and viewport.property("contentY") == 0
        panel.setParentItem(None)
    window.close()
    print("Tall CPU and network popups fit the work area and scroll to the last row")


def expand_frozen_group(engine):
    window = QQuickWindow()
    window.resize(500, 768)
    window.show()
    component = load(engine, "ui/ResourcePopup.qml")
    panel = component.createWithInitialProperties({"mode": "cpu", "opened": False})
    panel.setParentItem(window.contentItem())
    feed = next(item for item in panel.children() if item.property("snapshot") is not None)
    feed.setProperty("snapshot", {"rows": [["A",1,50,0], ["B",2,1,0], ["B",3,1,0]]})
    QTest.qWait(60)
    ranking = panel.findChild(QObject, "processRanking")
    point = ranking.mapToScene(QPointF(60, panel.property("rh")*1.5)).toPoint()
    QTest.mouseMove(window, point)
    QTest.qWait(60)
    feed.setProperty("snapshot", {"rows": [["A",1,1,0], ["B",2,30,0], ["B",3,20,0]]})
    QTest.mouseClick(window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    QTest.qWait(100)
    assert [r["name"] for r in panel.property("rows").toVariant()] == ["A","B","PID 2","PID 3"]
    QTest.mouseMove(window, QPoint(450, 20))
    QTest.qWait(60)
    assert not panel.property("hold").toVariant()
    assert panel.property("rows").toVariant()[0]["name"] == "B"
    window.close()
    print("Expanding a group keeps hover order until the pointer leaves")


def device_title(engine):
    component = load(engine, "ui/ResourcePopup.qml")
    for mode, name in (("net", "enp0s31f6"), ("net", "enx001122334455"), ("gpu", "Radeon " * 10)):
        panel = component.createWithInitialProperties({"mode": mode, "opened": False})
        feed = next(item for item in panel.children() if item.property("snapshot") is not None)
        feed.setProperty("snapshot", {"count": 2, "nic": name, "name": name})
        QTest.qWait(25)
        label = panel.findChild(QObject, "deviceTitle")
        assert name in label.property("text")
        assert label.mapToItem(panel, QPointF(label.width(), 0)).x() <= panel.width()-10
        if mode == "gpu":
            assert label.property("truncated")
    print("Long interface and GPU names stay within the popup header")


if __name__ == "__main__":
    app = QGuiApplication([])
    preload_ki18n()
    engine = QQmlEngine()
    thresholds(engine)
    ranking(engine)
    unattributed_traffic(engine)
    popup_height(engine)
    vertical_rates(engine)
    device_title(engine)
    expand_frozen_group(engine)
    app.setFont(QFont("Noto Sans Mono", 10))
    vertical_rates(engine)
