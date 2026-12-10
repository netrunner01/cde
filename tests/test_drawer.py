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
missing being kept, the Install Icon as a saved line (with the reading of
drawer files written before it was one), Copy/Paste through the clipboard,
entry labels painted at their real size, and entry tooltips.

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
        pm = QtGui.QPixmap(9, 9)
        pm.fill(QtGui.QColor("#808080"))
        self[key] = types.SimpleNamespace(img=pm)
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
    icon = apps / "cdemotif-install-icon.desktop"
    icon.write_text("[Desktop Entry]\nType=Application\nName=Install Icon\nExec=true\nNoDisplay=true\n")
    monkeypatch.setattr(D, "INSTALL_ICON", str(icon))
    return types.SimpleNamespace(tmp=tmp_path, apps=apps, icon=str(icon),
                                 opts=types.SimpleNamespace(panelcolor=5, fontantialias=True,
                                                            saturation=100, sharp=2))


def desktop(env, name, comment=None, exec_="true"):
    p = env.apps / (name + ".desktop")
    lines = ["[Desktop Entry]", "Type=Application", "Name=" + name.capitalize(), "Exec=" + exec_]
    if comment:
        lines.append("Comment=" + comment)
    p.write_text("\n".join(lines) + "\n")
    return str(p)


def drawerfile(env, *lines, name="TestDrawer", header=True):
    """A drawer file; header=False writes one as older panels and generate() do."""
    p = env.tmp / name
    p.write_text("".join(l + "\n" for l in ([D.DRAWER_HEADER] if header else []) + list(lines)))
    return str(p)


@pytest.fixture(autouse=True)
def _close_drawers():
    yield
    for d in list(D.Drawer.instancelist):
        D.Drawer.instancelist.remove(d)
        d.close()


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


def test_drawer_file_from_before_gets_the_install_icon_last(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    f = drawerfile(env, a, b, header=False)
    d = open_drawer(env, f)
    assert shown(d) == [a, b, env.icon]
    assert d.hasInstallIcon()
    d.addEntries([desktop(env, "gamma")])      # added entries go above it
    assert shown(d)[-1] == env.icon
    lines = open(f, encoding="utf-8").read().splitlines()
    assert lines[0] == D.DRAWER_HEADER
    assert lines[1:] == [a, b, str(env.apps / "gamma.desktop"), env.icon]


def test_drawer_file_from_before_listing_it_already_gets_no_second_one(env):
    a = desktop(env, "alpha")
    f = drawerfile(env, env.icon, a, header=False)
    d = open_drawer(env, f)
    assert shown(d) == [a, env.icon]
    d.saveDrawerFile()
    assert saved(f) == [a, env.icon]


def test_removed_install_icon_stays_removed(env):
    a = desktop(env, "alpha")
    f = drawerfile(env, a, header=False)
    d = open_drawer(env, f)
    d.setInstallIcon(False)
    assert shown(d) == [a]
    assert saved(f) == [a]
    d.close()
    D.Drawer.instancelist.remove(d)
    assert shown(open_drawer(env, f)) == [a]
    assert not D.drawerHasInstallIcon(f)


def test_rewritten_without_header_the_install_icon_comes_back(env):
    a = desktop(env, "alpha")
    f = drawerfile(env, a)
    assert not D.drawerHasInstallIcon(f)
    drawerfile(env, a, header=False)     # generate() rewrote it
    assert D.drawerHasInstallIcon(f)
    assert shown(open_drawer(env, f)) == [a, env.icon]


def test_empty_drawer_shows_the_install_icon_unsaved(env):
    f = drawerfile(env)
    d = open_drawer(env, f)
    assert shown(d) == [env.icon]
    assert d.entries() == [] and not d.hasInstallIcon()
    d.saveDrawerFile()
    assert open(f, encoding="utf-8").read() == D.DRAWER_HEADER + "\n"
    a = desktop(env, "alpha")
    d.addEntries([a])                    # the placeholder goes
    assert shown(d) == [a]
    d.deleteEntry(d.entries()[0])        # and comes back
    assert shown(d) == [env.icon]
    assert saved(f) == []


def test_add_and_remove_install_icon(env):
    a = desktop(env, "alpha")
    f = drawerfile(env, a)
    d = open_drawer(env, f)
    d.setInstallIcon(True)
    assert shown(d) == [a, env.icon] and saved(f) == [a, env.icon]
    d.setInstallIcon(True)
    assert saved(f) == [a, env.icon]
    d.setInstallIcon(False)
    assert shown(d) == [a] and saved(f) == [a]


def test_install_icon_of_a_closed_drawer(env):
    a = desktop(env, "alpha")
    f = drawerfile(env, a, header=False)
    assert D.drawerHasInstallIcon(f)
    D.setDrawerInstallIcon(f, False)
    assert open(f, encoding="utf-8").read().splitlines() == [D.DRAWER_HEADER, a]
    assert not D.drawerHasInstallIcon(f)
    D.setDrawerInstallIcon(f, True)
    assert saved(f) == [a, env.icon]
    assert D.drawerHasInstallIcon(f)


def test_install_icon_of_an_open_drawer_changes_live(env):
    a = desktop(env, "alpha")
    f = drawerfile(env, a)
    d = open_drawer(env, f)
    D.setDrawerInstallIcon(f, True)
    assert shown(d) == [a, env.icon]
    assert D.drawerHasInstallIcon(f)


def test_install_icon_not_installed_keeps_its_line(env, monkeypatch):
    a = desktop(env, "alpha")
    monkeypatch.setattr(D, "INSTALL_ICON", str(env.apps / "elsewhere" / "cdemotif-install-icon.desktop"))
    f = drawerfile(env, a, header=False)
    d = open_drawer(env, f)
    assert shown(d) == [a]
    d.saveDrawerFile()
    assert saved(f) == [a, D.INSTALL_ICON]    # comes back when it is installed


def test_copy_then_paste_into_another_drawer(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    src = open_drawer(env, drawerfile(env, a, b, name="Src"))
    f = drawerfile(env, b, name="Dst")
    dst = open_drawer(env, f)
    src.copyEntry(src.entries()[0])
    md = QtWidgets.QApplication.clipboard().mimeData()
    assert [u.toLocalFile() for u in md.urls()] == [a] and md.text() == a
    assert dst.clipboardEntries() == [a]
    assert dst.addEntries(dst.clipboardEntries()) is True
    assert saved(f) == [b, a]


def test_paste_takes_paths_from_text(env):
    a, b = desktop(env, "alpha"), desktop(env, "beta")
    other = env.tmp / "notes.txt"
    other.write_text("hello\n")
    QtWidgets.QApplication.clipboard().setText(
        "\n".join([" " + a + " ", QtCore.QUrl.fromLocalFile(b).toString(), str(other),
                   str(env.apps / "gone.desktop"), "some words"]))
    d = open_drawer(env, drawerfile(env))
    assert d.clipboardEntries() == [a, b]


def test_paste_with_nothing_usable_on_the_clipboard(env):
    QtWidgets.QApplication.clipboard().clear()
    d = open_drawer(env, drawerfile(env))
    assert d.clipboardEntries() == []


@pytest.mark.parametrize("colour,light", [("#ffffff", True), ("#c6b2a8", True), ("#000000", False),
                                          ("#686f82", False), ("#4f4f50", False), ("bogus", False),
                                          (None, False)])
def test_is_light_color(colour, light):
    import ColorFun
    assert ColorFun.isLightColor(colour) is light


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
@pytest.mark.parametrize("fontsize", [10, 14, 30])
def test_label_text_fits_its_label(env, monkeypatch, scale, fontsize):
    monkeypatch.setattr(Globals, "scalefactor", scale)
    monkeypatch.setattr(Globals, "fontSize", fontsize)
    short = desktop(env, "vi")
    long_ = desktop(env, "libreoffice-calc-with-a-long-name")
    d = open_drawer(env, drawerfile(env, short, long_))
    for e in d.entries():
        lab = e.label
        h = lab.height()
        fm = QtGui.QFontMetrics(D.TextLabel.textFont(env.opts, h, scale))
        assert int(h * 0.25) + fm.horizontalAdvance(lab.text) <= lab.width(), (lab.text, lab.width())


def _label_pixels(env, panel_bg, monkeypatch):
    monkeypatch.setitem(Globals.colorshash, "bg_color_5", panel_bg)
    d = open_drawer(env, drawerfile(env, desktop(env, "writer")))
    img = d.entries()[0].label.grab().toImage()
    return {img.pixelColor(x, y).name() for x in range(img.width()) for y in range(img.height())}


def test_label_is_black_on_a_light_panel(env, monkeypatch):
    px = _label_pixels(env, "#e0e0e0", monkeypatch)
    assert "#000000" in px and "#ffffff" not in px


def test_label_is_white_on_a_dark_panel(env, monkeypatch):
    px = _label_pixels(env, "#303040", monkeypatch)
    assert "#ffffff" in px and "#000000" not in px


def test_tooltip_is_the_description_else_the_command(env):
    a = desktop(env, "alpha", comment="Edit alpha files", exec_="alpha %F")
    b = desktop(env, "beta", exec_="beta --new-window")
    d = open_drawer(env, drawerfile(env, a, b))
    assert [e.toolTip() for e in d.entries()] == ["Edit alpha files", "beta --new-window"]
