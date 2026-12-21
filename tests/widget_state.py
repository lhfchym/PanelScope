"""Offscreen state transitions in the real shared QML controls."""
from pathlib import Path

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlComponent, QQmlEngine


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


if __name__ == "__main__":
    app = QGuiApplication([])
    engine = QQmlEngine()
    thresholds(engine)
