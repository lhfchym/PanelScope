# SPDX-FileCopyrightText: 2026 PanelScope contributors
# SPDX-License-Identifier: GPL-3.0-or-later

"""Run through tests/preview.sh in a private D-Bus session."""
import locale
import os

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQuick import QQuickItem
from PyQt6.QtTest import QTest

from tools.preview import arguments, create_view, session


def exercise():
    # gettext ignores LANGUAGE in the C locale. Prefer a translated label
    # when the test machine has a suitable locale, even on English desktops.
    expected = "Variable load"
    os.environ.update(LC_ALL="C.UTF-8", LANGUAGE="zh_CN")
    for name in ("zh_CN.UTF-8", "en_US.UTF-8"):
        try:
            locale.setlocale(locale.LC_MESSAGES, name)
        except locale.Error:
            continue
        os.environ["LC_ALL"] = name
        expected = "动态负载"
        break
    args = arguments(["all", "--mock", "--expand"])
    with session(args) as connection:
        app = QGuiApplication([])
        view = create_view(args, *connection)
        view.show()
        root = view.rootObject()
        for size in (16, 22, 24, 32, 96):
            assert not view.icon().pixmap(size, size).isNull(), size
        wordmark = root.findChild(QQuickItem, "wordmark")
        assert wordmark.isVisible() and wordmark.implicitWidth() > 0
        strip = root.findChild(QQuickItem, "strip")
        popup = root.findChild(QQuickItem, "popup")

        def click(x, expected):
            pos = strip.mapToScene(QPointF(x, 15)).toPoint()
            QTest.mouseClick(view, Qt.MouseButton.LeftButton, pos=pos)
            QTest.qWait(150)
            assert root.property("selected") == expected
            if expected:
                assert root.property("ready"), expected
                assert popup.property("item").property("mode") == expected

        def choose(name, index):
            field = root.findChild(QQuickItem, name)
            field.setProperty("currentIndex", index)
            field.activated.emit(index)
            QTest.qWait(1200)

        def gpu():
            return popup.property("item").property("d").toVariant()

        QTest.qWait(1600)
        assert root.property("ready")
        scenario = root.findChild(QQuickItem, "scenario")
        assert scenario.property("currentText") == expected, scenario.property("currentText")
        assert gpu()["name"].startswith("AMD")
        click(105, "cpu")
        click(170, "ram")
        click(240, "net")
        assert not root.property("uploading")
        footer = popup.property("item").findChild(QQuickItem, "unattributedRow")
        assert footer.isVisible()
        label = "Unattributed" if expected == "Variable load" else "未归属流量"
        assert any(item.property("text") == label for item in footer.childItems())
        click(400, "net")
        assert root.property("uploading")
        click(400, "")
        click(25, "gpu")
        choose("profile", 1)
        assert gpu()["name"].startswith("NVIDIA")
        choose("scenario", 4)
        assert gpu()["unavailable"]
        choose("scenario", 5)
        choose("device", 1)
        assert gpu()["shared"] and gpu()["name"].startswith("Intel")
        view.close()
        app.processEvents()
        print("Preview widget clicks, direction, GPU profiles, lost and dual devices passed")


if __name__ == "__main__":
    exercise()
