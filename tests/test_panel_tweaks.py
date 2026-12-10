# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""
Tests for the panel's right-click menus, save-after-edit and busy light
(scripts/cdepanel.py).

Importing cdepanel needs the whole app (X11, ImageMagick checks, every module
it imports), so the functions under test are taken from the source with `ast`
and run on their own, against small stand-ins for the panel:

  * busy light: launchedProcessGone / pruneBlinkerList, with real processes
    (no Qt needed);
  * menus: CdePanel.contextMenuEvent with QMenu.exec_ patched to record the
    items and pick one (PyQt5, offscreen);
  * save: postMutateComboButtons / clearComboButtonLauncher call saveAll.
"""
from __future__ import annotations

import ast
import os
import subprocess
import sys
import time

import pytest

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
SRC = os.path.join(SCRIPTS, "cdepanel.py")


def _functions(names, ns, cls=None):
    """Exec the named functions of cdepanel.py (module level, or methods of
    class `cls`) into namespace `ns` and return it."""
    tree = ast.parse(open(SRC, encoding="utf-8").read(), filename=SRC)
    body = tree.body
    if cls:
        body = next(n for n in tree.body
                    if isinstance(n, ast.ClassDef) and n.name == cls).body
    found = [n for n in body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert sorted(n.name for n in found) == sorted(names), "functions not found in cdepanel.py"
    exec(compile(ast.Module(body=found, type_ignores=[]), SRC, "exec"), ns)
    return ns


# --------------------------------------------------------------------------- #
# Busy light
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="module")
def busy():
    return _functions(["launchedProcessGone", "pruneBlinkerList"], {"os": os})


def test_prune_drops_ended_pids_only(busy):
    ended = {111}
    blinkers = [111, 222, "dummypid"]
    busy["pruneBlinkerList"](blinkers, gone=lambda pid: pid in ended)
    assert blinkers == [222, "dummypid"]


def test_prune_never_asks_about_placeholders(busy):
    asked = []
    blinkers = ["dummypid"]
    busy["pruneBlinkerList"](blinkers, gone=lambda pid: asked.append(pid) or True)
    assert blinkers == ["dummypid"] and asked == []


posix_only = pytest.mark.skipif(os.name != "posix", reason="POSIX process checks")


@posix_only
def test_running_child_is_not_gone(busy):
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        assert busy["launchedProcessGone"](p.pid) is False
    finally:
        p.kill()
        p.wait()


@posix_only
def test_ended_child_is_gone_and_reaped(busy):
    # a child of the panel that has exited is a zombie: os.kill(pid, 0) alone
    # would still succeed on it
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    deadline = time.time() + 10
    gone = False
    while not gone and time.time() < deadline:
        gone = busy["launchedProcessGone"](p.pid)
        if not gone:
            time.sleep(0.05)
    assert gone
    with pytest.raises(ChildProcessError):
        os.waitpid(p.pid, os.WNOHANG)   # already reaped
    p.wait()                            # subprocess copes with that


@posix_only
def test_pid_that_no_longer_exists_is_gone(busy):
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()   # reaped by subprocess: not our child any more, and gone
    assert busy["launchedProcessGone"](p.pid) is True


@posix_only
def test_other_users_process_counts_as_alive(busy):
    # pid 1 is not our child; os.kill(1, 0) gives PermissionError unless root
    assert busy["launchedProcessGone"](1) is False


# --------------------------------------------------------------------------- #
# Right-click menus
# --------------------------------------------------------------------------- #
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
    return app, QtCore, QtGui, QtWidgets


@pytest.fixture
def menu(qt, monkeypatch):
    """Run contextMenuEvent on a stand-in panel whose childAt() returns `child`;
    QMenu.exec_ records the item texts and returns the item named `pick`."""
    app, QtCore, QtGui, QtWidgets = qt
    calls = []
    ns = _functions(["contextMenuEvent"], {
        "QtWidgets": QtWidgets,
        "restartPanel": lambda: calls.append("restartPanel"),
        "exitProgram": lambda: calls.append("exitProgram"),
    }, cls="CdePanel")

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
        return next((x for x in m.actions() if x.text() == shown.get("pick")), None)

    monkeypatch.setattr(QtWidgets.QMenu, "exec_", fake_exec)

    def run(child=None, pick=None):
        panel = Panel()
        panel.child = child
        shown.clear()
        shown["pick"] = pick
        calls.clear()
        event = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Mouse, QtCore.QPoint(1, 1))
        ns["contextMenuEvent"](panel, event)
        return shown, calls, panel

    run.QtWidgets = QtWidgets
    run.QtCore = QtCore
    return run


PANEL_MENU = ["Restart", "Quit", "Minimize", "Re-position", "Settings", "Help"]
# a launcher's or drawer arrow's menu ends with these
BUTTON_MENU_TAIL = ["Restart", "Quit"]


def test_no_child_gets_panel_menu(menu):
    shown, _, _ = menu(child=None)
    assert shown["items"] == PANEL_MENU


def test_plain_widget_child_gets_panel_menu(menu):
    # a widget that is not a PicButton (no isLauncher / isDrawer attributes);
    # this used to raise AttributeError
    gap = menu.QtWidgets.QWidget()
    shown, _, _ = menu(child=gap)
    assert shown["items"] == PANEL_MENU


def _button(QtWidgets, **flags):
    vbox = QtWidgets.QWidget()
    b = QtWidgets.QWidget(vbox)
    b.isLauncher = b.isDrawer = b.isWorkspaceButton = False
    for k, v in flags.items():
        setattr(b, k, v)
    b._vbox = vbox   # keep the parent alive
    return b


def test_launcher_menu_has_its_own_items(menu):
    shown, _, _ = menu(child=_button(menu.QtWidgets, isLauncher=True))
    assert shown["items"] == ["New", "Move", "Show empty", "Delete button",
                              "Settings", "Help"] + BUTTON_MENU_TAIL


def test_drawer_arrow_menu_has_its_own_items(menu):
    shown, _, _ = menu(child=_button(menu.QtWidgets, isDrawer=True))
    assert shown["items"] == ["Hide drawer", "Pick drawer file", "New drawer",
                              "Settings", "Help"] + BUTTON_MENU_TAIL


def test_launcher_item_acts_on_its_button(menu):
    b = _button(menu.QtWidgets, isLauncher=True)
    _, calls, _ = menu(child=b, pick="Delete button")
    assert calls == ["deleteComboButton"]


def test_panel_menu_quit(menu):
    _, calls, _ = menu(child=None, pick="Quit")
    assert calls == ["exitProgram"]


def test_menu_is_deleted_after_use(menu):
    from PyQt5 import sip
    shown, _, _ = menu(child=None)
    m = shown["menu"]
    assert not sip.isdeleted(m)
    menu.QtCore.QCoreApplication.sendPostedEvents(None, menu.QtCore.QEvent.DeferredDelete)
    assert sip.isdeleted(m)


# --------------------------------------------------------------------------- #
# Layout edits are saved
# --------------------------------------------------------------------------- #
class _Recorder:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda *a: self.calls.append(name)


def test_new_delete_move_save_the_layout():
    ns = _functions(["postMutateComboButtons"], {}, cls="CdePanel")
    panel = _Recorder()
    panel.hbox = _Recorder()
    ns["postMutateComboButtons"](panel)
    assert "saveAll" in panel.calls


def test_show_empty_saves_the_layout(qt):
    _, _, QtGui, _ = qt

    class G:
        emptyxpm = ""

    ns = _functions(["clearComboButtonLauncher"], {"QtGui": QtGui, "Globals": G}, cls="CdePanel")
    panel = _Recorder()
    ns["clearComboButtonLauncher"](panel, _Recorder())
    assert panel.calls == ["saveAll"]
