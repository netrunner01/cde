#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""
Drawer editing without a window manager: Drawer and its entries are built on the
offscreen Qt platform, with Globals filled in with just enough for the widgets
(blank sprite pixmaps, one palette colour, the default font).

Covers adding entries (drop/paste go through Drawer.addEntries), duplicates,
non-.desktop files, Remove Entry saving at once, lines whose .desktop file is
missing being kept.

Run: QT_QPA_PLATFORM=offscreen pytest tests/test_drawer.py
"""
from __future__ import annotations

import os
import sys
import types

import pytest

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))

pytest.importorskip("PyQt5")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
try:
    from PyQt5 import QtCore, QtGui, QtWidgets
    import Drawer as D
except ImportError as exc:  # pragma: no cover - host without the app's deps
    pytest.skip(f"app Qt deps not importable here: {exc}", allow_module_level=True)
# the Globals Drawer.py sees (the characterization tests put a stand-in in sys.modules)
Globals = D.Globals


class _Sprites(dict):
    """Globals.IMG stand-in: every sprite tag is a small blank pixmap."""

    def __missing__(self, key):
        self[key] = types.SimpleNamespace(img=QtGui.QPixmap(9, 9))
        return self[key]


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def env(app, tmp_path, monkeypatch):
    """Globals for the widgets, and a folder of .desktop files."""
    monkeypatch.setattr(Globals, "IMG", _Sprites(), raising=False)
    monkeypatch.setattr(Globals, "scalefactor", 1.0, raising=False)
    monkeypatch.setattr(Globals, "font", "DejaVu Serif", raising=False)
    monkeypatch.setattr(Globals, "fontStyle", "Book", raising=False)
    monkeypatch.setattr(Globals, "fontSize", 14, raising=False)
    monkeypatch.setattr(Globals, "colorshash", {"bg_color_2": "#aeb2c3", "sel_color_2": "#000000",
                                                "fg_color_2": "#000000", "bg_color_5": "#aeb2c3"},
                        raising=False)
    monkeypatch.setattr(Globals, "defaultxpm", "", raising=False)
    monkeypatch.setattr(Globals, "EXECUTABLE", None, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    apps = tmp_path / "applications"
    apps.mkdir()
    finder = apps / "finder.desktop"
    finder.write_text("[Desktop Entry]\nType=Application\nName=Finder\nExec=true\n")
    monkeypatch.setattr(D.process_launch, "findAppBrowser", lambda: str(finder))
    return types.SimpleNamespace(tmp=tmp_path, apps=apps,
                                 opts=types.SimpleNamespace(panelcolor=5, fontantialias=True,
                                                            saturation=100, sharp=2))


def desktop(env, name, comment=None, exec_="true"):
    p = env.apps / (name + ".desktop")
    lines = ["[Desktop Entry]", "Type=Application", "Name=" + name.capitalize(), "Exec=" + exec_]
    if comment:
        lines.append("Comment=" + comment)
    p.write_text("\n".join(lines) + "\n")
    return str(p)


def drawerfile(env, *lines, name="TestDrawer"):
    p = env.tmp / name
    p.write_text("".join(l + "\n" for l in lines))
    return str(p)


def open_drawer(env, path):
    d = D.Drawer(path, env.opts)
    d.timer1.stop()      # would make the window sticky through the window manager
    return d


def shown(d):
    """Entry paths in the order the drawer shows them, top to bottom."""
    es = sorted(d.findChildren(D.DrawerEntry1), key=lambda e: e.y())
    return [e.desktopentrypath for e in es]


def saved(path):
    return [l for l in open(path, encoding="utf-8").read().splitlines() if l and not l.startswith("#")]


def test_drop_same_app_twice_adds_it_once(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    f = drawerfile(env, a)
    d = open_drawer(env, f)
    assert d.addEntries([b]) is True
    assert d.addEntries([b, a]) is False
    assert [e.desktopentrypath for e in d.entries()] == [a, b]
    assert saved(f) == [a, b]


def test_duplicate_lines_in_a_drawer_file_are_saved_once(env):
    a = desktop(env, "alpha")
    f = drawerfile(env, a, a)
    d = open_drawer(env, f)
    assert len(d.entries()) == 1
    d.saveDrawerFile()
    assert saved(f) == [a]


def test_non_desktop_and_missing_files_are_skipped(env):
    a = desktop(env, "alpha")
    other = env.tmp / "notes.txt"
    other.write_text("hello\n")
    f = drawerfile(env, a)
    d = open_drawer(env, f)
    assert d.addEntries([str(other), str(env.apps / "gone.desktop"), ""]) is False
    assert [e.desktopentrypath for e in d.entries()] == [a]


def test_broken_desktop_file_leaves_no_half_built_entry(env, monkeypatch):
    a = desktop(env, "alpha")
    bad = desktop(env, "bad")
    f = drawerfile(env, a)
    d = open_drawer(env, f)
    real = D.DesktopEntry.DesktopEntry

    def fail_for_bad(path, *args, **kw):
        if path == bad:
            raise ValueError("cannot parse")
        return real(path, *args, **kw)

    monkeypatch.setattr(D.DesktopEntry, "DesktopEntry", fail_for_bad)
    assert d.addEntries([bad]) is False
    assert [e.desktopentrypath for e in d.findChildren(D.DrawerEntry1) if not e.noSave] == [a]
    d.saveDrawerFile()
    assert saved(f) == [a]


def test_same_app_under_another_path_is_a_duplicate(env, monkeypatch):
    a, alias = desktop(env, "alpha"), desktop(env, "alpha_alias")
    import PicButtonCommand

    resolve = PicButtonCommand.PicButtonCommandLauncher1.resolve_desktop_entry
    monkeypatch.setattr(PicButtonCommand.PicButtonCommandLauncher1, "resolve_desktop_entry",
                        staticmethod(lambda p: a if p == alias else resolve(p)))
    d = open_drawer(env, drawerfile(env, a))
    assert d.addEntries([alias]) is False
    assert len(d.entries()) == 1


def test_drop_takes_file_urls_and_plain_paths(env):
    a, b, c = desktop(env, "alpha"), desktop(env, "beta"), desktop(env, "gamma")
    f = drawerfile(env, a)
    d = open_drawer(env, f)
    md = QtCore.QMimeData()
    md.setUrls([QtCore.QUrl.fromLocalFile(b), QtCore.QUrl(c), QtCore.QUrl.fromLocalFile(a)])
    ev = QtGui.QDropEvent(QtCore.QPointF(5, 5), QtCore.Qt.CopyAction, md,
                          QtCore.Qt.LeftButton, QtCore.Qt.NoModifier)
    d.dropEvent(ev)
    assert saved(f) == [a, b, c]


def test_remove_entry_saves_at_once(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    f = drawerfile(env, a, b)
    d = open_drawer(env, f)
    entry = [e for e in d.entries() if e.desktopentrypath == a][0]
    d.deleteEntry(entry)
    d.deleteEntry(entry)     # a second call is harmless
    assert saved(f) == [b]
    assert [e.desktopentrypath for e in d.entries()] == [b]


def test_line_of_a_missing_app_is_kept(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    gone = str(env.apps / "uninstalled.desktop")
    f = drawerfile(env, a, gone, b)
    d = open_drawer(env, f)
    assert [e.desktopentrypath for e in d.entries()] == [a, b]
    d.saveDrawerFile()
    assert gone in saved(f)
    d.deleteEntry(d.entries()[0])
    assert saved(f) == [b, gone]


def test_line_of_an_unreadable_desktop_file_is_kept(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    upgrading = env.apps / "upgrading.desktop"
    upgrading.write_text("")             # truncated mid package upgrade
    f = drawerfile(env, a, str(upgrading), b)
    d = open_drawer(env, f)
    assert [e.desktopentrypath for e in d.entries()] == [a, b]
    d.saveDrawerFile()
    assert saved(f) == [a, b, str(upgrading)]
    desktop(env, "upgrading")            # the upgrade is done
    d = open_drawer(env, f)
    assert [e.desktopentrypath for e in d.entries()] == [a, b, str(upgrading)]


def test_missing_app_added_again_is_saved_once(env):
    a = desktop(env, "alpha")
    back = str(env.apps / "back.desktop")
    f = drawerfile(env, a, back)
    d = open_drawer(env, f)
    desktop(env, "back")                 # reinstalled while the drawer is open
    assert d.addEntries([back]) is True
    assert saved(f) == [a, back]
