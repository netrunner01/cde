# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""
Lines of a drawer file whose .desktop file is missing are kept when the drawer is saved.

Drawers are built on the offscreen Qt platform, with Globals filled in with
just enough for the widgets (blank sprites, one palette), a temporary HOME
holding the Install Icon .desktop file, and icon lookup and label rendering
stubbed out so nothing outside the temporary folder is read or written.

Run: QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_drawer_missing_lines.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import types

import pytest

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "scripts"))

pyqt = pytest.importorskip("PyQt5")
if not isinstance(vars(pyqt).get("__file__"), str):
    # tests/characterization/_legacy_env.py puts a stub PyQt5 in sys.modules
    # on hosts without it
    pytest.skip("PyQt5 is a stub here", allow_module_level=True)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
try:
    from PyQt5 import QtCore, QtGui, QtWidgets
    import Drawer as D
except ImportError as exc:  # pragma: no cover - host without the app's deps
    pytest.skip(f"app Qt deps not importable here: {exc}", allow_module_level=True)


class _Sprites(dict):
    """Globals.IMG stand-in: every sprite tag is a small blank pixmap."""

    def __missing__(self, key):
        pm = QtGui.QPixmap(9, 9)
        pm.fill(QtGui.QColor("#808080"))
        self[key] = types.SimpleNamespace(img=pm)
        return self[key]


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def env(app, tmp_path, monkeypatch):
    G = D.Globals
    monkeypatch.setattr(G, "IMG", _Sprites(), raising=False)
    monkeypatch.setattr(G, "scalefactor", 1.0, raising=False)
    monkeypatch.setattr(G, "colorshash", {"bg_color_2": "#aeb2c3", "sel_color_2": "#000000",
                                          "fg_color_2": "#000000"}, raising=False)
    monkeypatch.setattr(G, "EXECUTABLE", None, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(D, "findIconFromName1", lambda name, *a, **k: "")
    monkeypatch.setattr(D, "createTextIcon", lambda text, size, dest, opts=None: 40)
    # every drawer shows the Install Icon, found in ~/.local/share/applications
    local = tmp_path / ".local" / "share" / "applications"
    local.mkdir(parents=True)
    icon = local / "cdemotif-install-icon.desktop"
    icon.write_text("[Desktop Entry]\nType=Application\nName=Install Icon\nExec=true\n")
    apps = tmp_path / "apps"
    apps.mkdir()
    yield types.SimpleNamespace(tmp=tmp_path, apps=apps, icon=str(icon),
                                opts=types.SimpleNamespace())
    for d in list(D.Drawer.instancelist):
        D.Drawer.instancelist.remove(d)
        d.close()


def desktop(env, name):
    p = env.apps / (name + ".desktop")
    p.write_text("[Desktop Entry]\nType=Application\nName=%s\nExec=true\n" % name)
    return str(p)


def drawerfile(env, *lines):
    p = env.tmp / "TestDrawer"
    p.write_text("".join(l + "\n" for l in lines))
    return str(p)


def open_drawer(env, path):
    d = D.Drawer(path, env.opts)
    d.timer1.stop()      # would make the window sticky through the window manager
    d.x0, d.y0bottom = 0, 600   # set by the panel's openDrawer
    d.mainwindow = types.SimpleNamespace(positionDrawers=lambda: None)
    return d


def entries(d):
    """Entry paths, top to bottom, without the Install Icon."""
    es = sorted(d.findChildren(D.DrawerEntry1), key=lambda e: e.y())
    return [e.desktopentrypath for e in es if not e.noSave]


def saved(path):
    return [l for l in open(path, encoding="utf-8").read().splitlines() if l]


def test_line_of_a_missing_app_survives_open_and_save(env):
    a = desktop(env, "alpha")
    gone = str(env.apps / "uninstalled-for-now.desktop")
    path = drawerfile(env, gone, a)
    d = open_drawer(env, path)
    assert entries(d) == [a]
    d.saveDrawerFile()                # every close saves
    assert saved(path) == [a, gone]   # kept, after the entries
    # and it shows again once the app is back
    desktop(env, "uninstalled-for-now")
    d2 = open_drawer(env, path)
    assert entries(d2) == [a, gone]


def test_kept_line_is_not_saved_twice_once_the_app_is_back(env):
    a = desktop(env, "alpha")
    gone = str(env.apps / "back.desktop")
    path = drawerfile(env, a, gone)
    d = open_drawer(env, path)
    desktop(env, "back")
    e = D.DrawerEntry1(gone, env.opts, d)    # dropped in again
    d.saveDrawerFile()
    assert saved(path) == [a, gone]
    d.deleteEntry(e)                         # and removed again: stays removed
    d.saveDrawerFile()
    assert saved(path) == [a]
