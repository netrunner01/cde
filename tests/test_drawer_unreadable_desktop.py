# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
"""
A drawer opens, and a drop is ignored, when a .desktop file can't be parsed.

Drawers are built on the offscreen Qt platform, with Globals filled in with
just enough for the widgets (blank sprites, one palette), a temporary HOME
holding the Install Icon .desktop file, and icon lookup and label rendering
stubbed out so nothing outside the temporary folder is read or written.

Run: QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_drawer_unreadable_desktop.py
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


def test_drawer_opens_with_an_empty_desktop_file(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    empty = env.apps / "empty.desktop"
    empty.write_text("")              # e.g. truncated during a package upgrade
    d = open_drawer(env, drawerfile(env, a, str(empty), b))
    assert entries(d) == [a, b]


def test_drawer_opens_with_a_broken_desktop_file(env):
    a = desktop(env, "alpha")
    broken = env.apps / "broken.desktop"
    broken.write_text("this is not a desktop entry\n")
    d = open_drawer(env, drawerfile(env, str(broken), a))
    # no half-built entry for the broken file either (it would be saved)
    assert [e.desktopentrypath for e in d.findChildren(D.DrawerEntry1)] == [a, env.icon]


def drop(d, *paths):
    mime = QtCore.QMimeData()
    mime.setUrls([QtCore.QUrl.fromLocalFile(p) for p in paths])
    ev = QtGui.QDropEvent(QtCore.QPointF(5, 5), QtCore.Qt.CopyAction, mime,
                          QtCore.Qt.LeftButton, QtCore.Qt.NoModifier)
    d.dropEvent(ev)


def test_drop_of_a_file_that_is_not_a_desktop_entry_is_ignored(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    path = drawerfile(env, a)
    d = open_drawer(env, path)
    note = env.tmp / "notes.txt"
    note.write_text("shopping list\n")
    drop(d, str(note), b)
    assert entries(d) == [a, b]
    assert saved(path) == [a, b]


def test_drop_of_a_broken_desktop_file_is_ignored(env):
    a = desktop(env, "alpha")
    path = drawerfile(env, a)
    d = open_drawer(env, path)
    broken = env.apps / "broken.desktop"
    broken.write_text("garbage\n")
    drop(d, str(broken))
    assert entries(d) == [a]
    assert saved(path) == [a]


def test_icon_cacher_skips_an_unreadable_desktop_file(tmp_path, monkeypatch):
    """The startup icon cacher keeps going past an empty .desktop line."""
    import ColorFun

    drawers = tmp_path / "drawers"
    drawers.mkdir()
    empty = tmp_path / "upgrading.desktop"
    empty.write_text("")
    good = tmp_path / "good.desktop"
    good.write_text("[Desktop Entry]\nType=Application\nName=Good\nExec=true\nIcon=good-icon\n")
    (drawers / "Tools").write_text("# a comment that mentions desktop\n%s\n%s\n" % (empty, good))
    monkeypatch.setattr(ColorFun.Globals, "drawerdir", str(drawers), raising=False)
    looked_up = []
    monkeypatch.setattr(ColorFun, "findIconFromName1", lambda name: looked_up.append(name))

    ColorFun.cacheIcons()

    assert looked_up == ["good-icon"]
