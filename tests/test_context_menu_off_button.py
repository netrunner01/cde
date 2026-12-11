# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""
A right-click on the panel that does not hit a button gets the panel menu.

Importing cdepanel needs the whole app (X11, ImageMagick checks, every module
it imports), so the methods under test are taken from the source with `ast`
and run on a small stand-in for the panel.

Run: QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_context_menu_off_button.py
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


PANEL_MENU = ["Restart", "Quit", "Minimize", "Re-position", "Settings", "Help"]


def test_no_child_gets_the_panel_menu(rightclick):
    shown, _ = rightclick(child=None)
    assert shown["items"] == PANEL_MENU


def test_bottom_row_of_a_button_column_gets_the_panel_menu(qt, rightclick):
    # When the panel height is not 85, the buttons of a column (a VBox) end one
    # pixel above its bottom, so childAt() at the bottom row returns the VBox.
    # That raised AttributeError ('VBox' object has no attribute 'isLauncher').
    QtCore, QtGui, QtWidgets = qt
    column = QtWidgets.QWidget()      # like VBox: a plain widget, no button flags
    shown, _ = rightclick(child=column)
    assert shown["items"] == PANEL_MENU


def test_launcher_still_gets_its_menu(qt, rightclick):
    QtCore, QtGui, QtWidgets = qt
    column = QtWidgets.QWidget()
    b = QtWidgets.QWidget(column)
    b.isLauncher, b.isDrawer = True, False
    shown, _ = rightclick(child=b)
    assert "Delete button" in shown["items"]
