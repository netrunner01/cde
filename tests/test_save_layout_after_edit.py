# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""
New, Delete button, Move and Show empty save the panel layout.

Importing cdepanel needs the whole app (X11, ImageMagick checks, every module
it imports), so the methods under test are taken from the source with `ast`
and run on a small stand-in for the panel.

Run: QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_save_layout_after_edit.py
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


class _Recorder:
    """Stand-in panel/button: every method call is recorded by name."""

    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda *a: self.calls.append(name)


def test_new_delete_and_move_save_the_layout():
    # insertComboButtonAfter (New), deleteComboButton (Delete button) and the
    # Move steps all end in postMutateComboButtons
    ns = _methods(["postMutateComboButtons"], {})
    panel = _Recorder()
    panel.hbox = _Recorder()
    ns["postMutateComboButtons"](panel)
    assert "saveAll" in panel.calls


@pytest.mark.parametrize("edit", ["insertComboButtonAfter", "deleteComboButton"])
def test_new_and_delete_end_in_post_mutate(edit):
    ns = _methods([edit], {})
    panel = _Recorder()

    class Hbox:
        def children(self):
            return [vbox, other]

    vbox, other = _Recorder(), _Recorder()
    panel.hbox = Hbox()
    ns[edit](panel, vbox)
    assert panel.calls[-1] == "postMutateComboButtons"


@pytest.fixture(scope="module")
def qtgui():
    pyqt = pytest.importorskip("PyQt5")
    if not isinstance(vars(pyqt).get("__file__"), str):
        # tests/characterization/_legacy_env.py puts a stub PyQt5 in sys.modules
        # on hosts without it
        pytest.skip("PyQt5 is a stub here")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5 import QtGui, QtWidgets
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    yield QtGui
    del app   # keep the application alive while the module's tests run


def test_show_empty_saves_the_layout(qtgui):
    QtGui = qtgui

    class G:
        emptyxpm = ""

    ns = _methods(["clearComboButtonLauncher"], {"QtGui": QtGui, "Globals": G})
    panel = _Recorder()
    ns["clearComboButtonLauncher"](panel, _Recorder())
    assert panel.calls == ["saveAll"]
