# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""
The panel's right-click menu is freed after use.

Importing cdepanel needs the whole app (X11, ImageMagick checks, every module
it imports), so the methods under test are taken from the source with `ast`
and run on a small stand-in for the panel.

Run: QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_free_panel_menu.py
"""
from __future__ import annotations

import ast
import os

import pytest

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
SRC = os.path.join(SCRIPTS, "cdepanel.py")


def _methods(names, ns):
    """Exec the named CdePanel methods of cdepanel.py into namespace `ns`."""
    tree = ast.parse(open(SRC, encoding="utf-8").read(), filename=SRC)
    body = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CdePanel").body
    found = [n for n in body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert sorted(n.name for n in found) == sorted(names), "methods not found in cdepanel.py"
    exec(compile(ast.Module(body=found, type_ignores=[]), SRC, "exec"), ns)
    return ns


@pytest.fixture(scope="module")
def qt():
    pyqt = pytest.importorskip("PyQt5")
    if not isinstance(vars(pyqt).get("__file__"), str):
        # tests/characterization/_legacy_env.py puts a stub PyQt5 in sys.modules
        # on hosts without it
        pytest.skip("PyQt5 is a stub here")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5 import QtCore, QtGui, QtWidgets
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield QtCore, QtGui, QtWidgets
    del app   # keep the application alive while the module's tests run


@pytest.fixture
def rightclick(qt, monkeypatch):
    """Run contextMenuEvent on a stand-in panel whose childAt() returns `child`.
    QMenu.exec_ records the menu and its items and picks nothing."""
    QtCore, QtGui, QtWidgets = qt
    calls = []
    ns = _methods(["contextMenuEvent"], {
        "QtWidgets": QtWidgets,
        "restartPanel": lambda: calls.append("restartPanel"),
        "exitProgram": lambda: calls.append("exitProgram"),
    })

    class Panel(QtWidgets.QWidget):
        moveComboButtonInProgress = False
        child = None

        def childAt(self, pos):
            return self.child

        def __getattr__(self, name):
            # every panel action just records its name
            return lambda *a: calls.append(name)

    shown = {}

    def fake_exec(m, *a):
        shown["menu"] = m
        shown["items"] = [x.text() for x in m.actions() if not x.isSeparator()]
        return None

    monkeypatch.setattr(QtWidgets.QMenu, "exec_", fake_exec)
    panels = []

    def run(child=None):
        panel = Panel()
        panels.append(panel)
        panel.child = child
        shown.clear()
        event = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Mouse, QtCore.QPoint(1, 1))
        ns["contextMenuEvent"](panel, event)
        return shown, panel

    return run


def test_menu_is_deleted_after_use(qt, rightclick):
    QtCore, QtGui, QtWidgets = qt
    from PyQt5 import sip
    handle = QtWidgets.QWidget()       # a panel button that is no launcher or drawer arrow
    handle.isLauncher = handle.isDrawer = False
    menus = []
    for _ in range(3):
        shown, panel = rightclick(child=handle)
        menus.append(shown["menu"])
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    assert all(sip.isdeleted(m) for m in menus)
    assert panel.findChildren(QtWidgets.QMenu) == []
