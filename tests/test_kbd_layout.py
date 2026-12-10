#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""The keyboard layout flag (KbdLayout.py): reading the layout list, layout names,
the drawn and SVG flags, switching, hiding without layouts, the right-click menu and
its settings command, and the kbdflag option in the panel.

Runs offscreen (QT_QPA_PLATFORM=offscreen). XKB is always a stand-in here: the tests
never open an X display, so they cannot change the keyboard layout of the session
they run in. Switching on a real X server is checked by hand.
"""
import ast
import os
import sys
import types

import pytest

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "scripts"))

pytest.importorskip("PyQt5")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from PyQt5 import QtCore, QtGui, QtWidgets  # noqa: E402

try:
    import KbdLayout  # noqa: E402
except ImportError as exc:  # pragma: no cover - depends on the host
    pytest.skip(f"app Qt deps not importable here: {exc}", allow_module_level=True)


@pytest.fixture(autouse=True)
def no_display(monkeypatch):
    """Nothing here may reach a real X server (and its keyboard layout)."""
    monkeypatch.delenv("DISPLAY", raising=False)

    def refuse():
        raise RuntimeError("tests must not open an X display")
    monkeypatch.setattr(KbdLayout, "Xkb", refuse)


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


class FakeXkb:
    def __init__(self, lays, group=0):
        self.lays, self.g, self.locked = list(lays), group, []
        self.calls = {"group": 0, "layouts": 0}

    def group(self):
        self.calls["group"] += 1
        return self.g

    def lock_group(self, g):
        self.locked.append(g)
        self.g = g

    def layouts(self):
        self.calls["layouts"] += 1
        return list(self.lays)


def panel(font=None):
    return types.SimpleNamespace(opts=types.SimpleNamespace(panelcolor=5, font=font))


_parents = []      # keep the stand-in parents (and so their flags) alive


def parent_widget():
    w = QtWidgets.QWidget()
    _parents.append(w)
    return w


def flag(lays, group=0):
    xkb = FakeXkb(lays, group)
    f = KbdLayout.KbdFlag(panel(), parent_widget(), xkb=xkb)
    f.timer.stop()
    return f, xkb


# ------------------------------------------------------------------ parsing
def test_parse_rules_names():
    raw = b"evdev\0pc105\0us,de,ru\0,nodeadkeys,phonetic\0grp:alt_shift_toggle\0"
    assert KbdLayout.parse_rules_names(raw) == [("us", ""), ("de", "nodeadkeys"), ("ru", "phonetic")]
    assert KbdLayout.parse_rules_names(b"evdev\0pc105\0us\0\0\0") == [("us", "")]
    assert KbdLayout.parse_rules_names(b"") == []
    assert KbdLayout.parse_rules_names(b"evdev\0pc105\0us,,de\0\0\0") == [("us", ""), ("de", "")]


def test_layout_name_from_rules_list(tmp_path, monkeypatch):
    lst = tmp_path / "evdev.lst"
    lst.write_text("! model\n  pc105  Generic 105-key PC\n\n! layout\n  us  English (US)\n"
                   "  de  German\n\n! variant\n  nodeadkeys  de: German (no dead keys)\n")
    monkeypatch.setattr(KbdLayout, "RULES_LST", [str(tmp_path / "missing.lst"), str(lst)])
    monkeypatch.setattr(KbdLayout, "_names", None)
    assert KbdLayout.layout_name("us") == "English (US)"
    assert KbdLayout.layout_name("de", "nodeadkeys") == "German (no dead keys)"
    assert KbdLayout.layout_name("de", "neo") == "German (neo)"
    assert KbdLayout.layout_name("xx") == "xx"


# ------------------------------------------------------------------ flags
def render(code, w=40, h=26):
    img = QtGui.QImage(w, h, QtGui.QImage.Format_RGB32)
    img.fill(QtGui.QColor("#123456"))
    p = QtGui.QPainter(img)
    ok = KbdLayout.draw_flag(p, QtCore.QRectF(0, 0, w, h), code)
    p.end()
    return ok, img


@pytest.mark.parametrize("code,points", [
    ("de", {(20, 2): "#000000", (20, 13): "#dd0000", (20, 23): "#ffce00"}),
    ("fr", {(2, 13): "#0055a4", (20, 13): "#ffffff", (37, 13): "#ef4135"}),
    ("se", {(2, 2): "#006aa7", (14, 2): "#fecc00", (30, 13): "#fecc00"}),
    ("jp", {(2, 2): "#ffffff", (20, 13): "#bc002d"}),
    ("us", {(2, 2): "#3c3b6e", (38, 1): "#b22234"}),
])
def test_drawn_flags(app, monkeypatch, tmp_path, code, points):
    monkeypatch.setattr(KbdLayout, "FLAG_DIRS", [str(tmp_path)])     # no SVGs here
    ok, img = render(code)
    assert ok
    for (x, y), col in points.items():
        assert img.pixelColor(x, y).name() == col, (code, x, y)


def test_every_drawn_flag_paints(app, monkeypatch, tmp_path):
    monkeypatch.setattr(KbdLayout, "FLAG_DIRS", [str(tmp_path)])
    for code in KbdLayout.FLAGS:
        ok, img = render(code)
        assert ok, code
        assert img.pixelColor(20, 13).name() != "#123456", code


def test_unknown_layout_has_no_flag(app, monkeypatch, tmp_path):
    monkeypatch.setattr(KbdLayout, "FLAG_DIRS", [str(tmp_path)])
    ok, img = render("xx")
    assert not ok
    assert img.pixelColor(20, 13).name() == "#123456"


def test_svg_flag_preferred_and_broken_svg_falls_back(app, monkeypatch, tmp_path):
    (tmp_path / "de.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="13">'
        '<rect width="20" height="13" fill="#00ff00"/></svg>')
    (tmp_path / "fr.svg").write_text("not an svg")
    monkeypatch.setattr(KbdLayout, "FLAG_DIRS", [str(tmp_path)])
    try:
        from PyQt5 import QtSvg  # noqa: F401
        have_svg = True
    except ImportError:
        have_svg = False
    ok, img = render("de")
    assert ok
    assert img.pixelColor(20, 13).name() == ("#00ff00" if have_svg else "#dd0000")
    ok, img = render("fr")                     # unreadable SVG: the drawn flag
    assert ok
    assert img.pixelColor(2, 13).name() == "#0055a4"


# ------------------------------------------------------------------ widget
def test_hidden_without_xkb(app):
    f = KbdLayout.KbdFlag(panel(), parent_widget())   # Xkb() refuses (fixture)
    assert f.xkb is None
    assert f.isHidden()
    assert not f.timer.isActive()
    f.switch(1)                                  # nothing to switch, nothing raises
    f.poll()


def test_hidden_until_layouts_known(app):
    f, xkb = flag([])
    assert f.isHidden()
    xkb.lays = [("us", ""), ("de", "")]
    f.poll()                                     # while hidden every poll reads the list
    assert not f.isHidden()
    assert f.current() == ("us", "")
    xkb.lays = []
    for _ in range(f.RELOAD_TICKS):
        f.poll()
    assert f.isHidden()


def test_poll_cadence(app):
    """Shown: the group every poll, the list every RELOAD_TICKS polls. Hidden (no
    layouts): only the list, on a timer RELOAD_TICKS times slower."""
    f, xkb = flag([])
    assert f.timer.interval() == f.POLL_MS * f.RELOAD_TICKS
    for _ in range(3):
        f.poll()
    assert xkb.calls == {"group": 1, "layouts": 4}       # 1 each at start, then 1 list per poll
    xkb.lays = [("us", ""), ("de", "")]
    f.poll()
    assert f.timer.interval() == f.POLL_MS
    xkb.calls = {"group": 0, "layouts": 0}
    for _ in range(2 * f.RELOAD_TICKS):
        f.poll()
    assert xkb.calls == {"group": 2 * f.RELOAD_TICKS, "layouts": 2}
    xkb.lays = []
    for _ in range(f.RELOAD_TICKS):
        f.poll()
    assert f.isHidden() and f.timer.interval() == f.POLL_MS * f.RELOAD_TICKS


def test_group_beyond_layout_list(app):
    """The server's group is past the listed layouts (the rules property and the
    keymap disagree): the flag shows the unknown code and does not re-read the list
    on every poll."""
    f, xkb = flag([("us", "")], group=1)
    assert f.current() == ("", "")
    xkb.calls = {"group": 0, "layouts": 0}
    for _ in range(2 * f.RELOAD_TICKS):
        f.poll()
    assert xkb.calls["layouts"] == 2
    xkb.lays = [("us", ""), ("de", "")]          # a re-read finds the group's layout
    for _ in range(f.RELOAD_TICKS):
        f.poll()
    assert f.current() == ("de", "")


def test_new_group_beyond_list_rereads_at_once(app):
    f, xkb = flag([("us", "")])
    xkb.lays, xkb.g = [("us", ""), ("de", "")], 1
    f.poll()
    assert f.current() == ("de", "")


def test_click_and_wheel_switch_layouts(app):
    f, xkb = flag([("us", ""), ("de", ""), ("ru", "")])
    f.resize(22, 15)
    assert not f.isHidden()
    pos = QtCore.QPointF(5, 5)
    for kind in (QtCore.QEvent.MouseButtonPress, QtCore.QEvent.MouseButtonRelease):
        QtWidgets.QApplication.sendEvent(f, QtGui.QMouseEvent(
            kind, pos, QtCore.Qt.LeftButton, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier))
    assert xkb.locked == [1] and f.current() == ("de", "")

    def wheel(dy):
        QtWidgets.QApplication.sendEvent(f, QtGui.QWheelEvent(
            pos, pos, QtCore.QPoint(), QtCore.QPoint(0, dy), QtCore.Qt.NoButton,
            QtCore.Qt.NoModifier, QtCore.Qt.NoScrollPhase, False))
    wheel(-120)
    assert f.current() == ("ru", "")
    wheel(-120)
    assert f.current() == ("us", "")             # wraps around
    wheel(120)
    assert f.current() == ("ru", "")
    assert xkb.locked == [1, 2, 0, 2]


@pytest.mark.parametrize("mod", [QtCore.Qt.NoModifier, QtCore.Qt.ControlModifier, QtCore.Qt.ShiftModifier])
def test_modified_wheel_goes_to_the_panel(app, monkeypatch, mod):
    """Ctrl+wheel (resize) and Shift+wheel (sharpen) are ignored, so Qt passes them on
    to the panel (CdePanel.wheelEvent); a plain wheel switches and stays here. Qt does
    not propagate synthesized wheel events, so this checks the accepted flag."""
    f, xkb = flag([("us", ""), ("de", "")])
    f.resize(22, 15)
    monkeypatch.setattr(QtWidgets.QApplication, "keyboardModifiers", staticmethod(lambda: mod))
    pos = QtCore.QPointF(5, 5)
    ev = QtGui.QWheelEvent(pos, pos, QtCore.QPoint(), QtCore.QPoint(0, -120), QtCore.Qt.NoButton,
                           mod, QtCore.Qt.NoScrollPhase, False)
    QtWidgets.QApplication.sendEvent(f, ev)
    plain = mod == QtCore.Qt.NoModifier
    assert ev.isAccepted() == plain
    assert xkb.locked == ([1] if plain else [])


def test_single_layout_does_not_switch(app):
    f, xkb = flag([("us", "")])
    f.switch(1)
    assert xkb.locked == []


def test_tooltip_names_layout(app, monkeypatch):
    monkeypatch.setattr(KbdLayout, "_names", {"de": "German"})
    f, xkb = flag([("us", ""), ("de", "")], group=1)
    assert f.toolTip().startswith("Keyboard: German\n")


def test_menu_lists_layouts_and_settings(app, monkeypatch):
    monkeypatch.setattr(KbdLayout, "_names", {"us": "English (US)", "de": "German"})
    monkeypatch.setattr(KbdLayout, "settings_command", lambda: ["xfce4-keyboard-settings"])
    ran = []
    monkeypatch.setattr(KbdLayout, "run_bg", lambda argv: ran.append(argv))
    f, xkb = flag([("us", ""), ("de", "")])
    acts = [a for a in f.menu().actions()]
    texts = [a.text() for a in acts]
    assert texts == ["English (US)", "German", "", "Keyboard settings..."]
    assert acts[0].isChecked() and not acts[1].isChecked()
    acts[1].trigger()
    assert xkb.locked == [1]
    acts[3].trigger()
    assert ran == [["xfce4-keyboard-settings"]]


def test_context_menu_is_deleted_after_use(app, monkeypatch):
    f, xkb = flag([("us", ""), ("de", "")])
    shown = []

    class Menu(QtWidgets.QMenu):
        def exec_(self, pos):
            shown.append(pos)
    monkeypatch.setattr(QtWidgets, "QMenu", Menu)
    for _ in range(3):
        QtWidgets.QApplication.sendEvent(f, QtGui.QContextMenuEvent(
            QtGui.QContextMenuEvent.Mouse, QtCore.QPoint(5, 5), QtCore.QPoint(5, 5)))
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)
    assert len(shown) == 3
    assert f.findChildren(QtWidgets.QMenu) == []


def test_menu_without_settings_dialog(app, monkeypatch):
    monkeypatch.setattr(KbdLayout, "settings_command", lambda: None)
    f, xkb = flag([("us", ""), ("de", "")])
    acts = f.menu().actions()
    assert len(acts) == 2
    assert "Keyboard settings..." not in [a.text() for a in acts]
    assert not any(a.isSeparator() for a in acts)


def test_settings_command_per_desktop(monkeypatch):
    have = set()
    monkeypatch.setattr(KbdLayout.shutil, "which", lambda n: "/usr/bin/" + n if n in have else None)
    assert KbdLayout.settings_command("xfce") is None             # nothing installed
    have.add("xfce4-settings-manager")
    assert KbdLayout.settings_command("xfce") == ["xfce4-settings-manager", "--dialog", "keyboard-settings"]
    have.add("xfce4-keyboard-settings")
    assert KbdLayout.settings_command("xfce") == ["xfce4-keyboard-settings"]
    assert KbdLayout.settings_command("gnome") is None            # Xfce's dialog only on Xfce
    assert KbdLayout.settings_command("lxqt") is None
    have.add("lxqt-config-input")
    assert KbdLayout.settings_command("lxqt") == ["lxqt-config-input"]


def test_text_fallback_uses_panel_font(app, monkeypatch):
    monkeypatch.setattr(KbdLayout.Globals, "font", "DejaVu Sans Mono", raising=False)
    f, xkb = flag([("xx", "")])
    assert f.textFont(10).family() == "DejaVu Sans Mono"
    assert f.textFont(10).pixelSize() == 10
    monkeypatch.setattr(KbdLayout.Globals, "font", None, raising=False)
    f.panel.opts.font = "DejaVu Serif"
    assert f.textFont(10).family() == "DejaVu Serif"


def test_paints_code_when_no_flag(app, monkeypatch, tmp_path):
    monkeypatch.setattr(KbdLayout, "FLAG_DIRS", [str(tmp_path)])
    monkeypatch.setattr(KbdLayout.Globals, "colorshash", {"ts_color_5": "#ffffff", "bs_color_5": "#000000",
                                                "bg_color_5": "#808080", "fg_color_5": "#000000"},
                        raising=False)
    f, xkb = flag([("xx", "")])
    f.resize(42, 28)
    img = f.grab().toImage()
    assert img.pixelColor(0, 0).name() == "#000000"              # sunken frame: dark top-left
    assert img.pixelColor(41, 27).name() == "#ffffff"            # light bottom-right
    assert img.pixelColor(2, 2).name() == "#808080"              # panel background
    dark = sum(img.pixelColor(x, y).name() == "#000000"
               for x in range(2, 40) for y in range(2, 26))
    assert dark > 10                                             # the code drawn as text


# ------------------------------------------------------------------ the panel
def _cdepanel_source():
    with open(os.path.join(SCRIPTS, "cdepanel.py"), encoding="utf-8") as fh:
        return fh.read()


def test_kbdflag_default_on():
    tree = ast.parse(_cdepanel_source())
    found = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Attribute) and t.attr == "kbdflag"
                     and isinstance(t.value, ast.Name) and t.value.id == "defaultopts" for t in n.targets)]
    assert len(found) == 1 and found[0].value.value is True


@pytest.fixture
def panel_module(app, monkeypatch, tmp_path):
    """cdepanel, with stand-in sprites in the Globals every panel module sees (the
    characterization tests swap the Globals module, so set it on each one)."""
    try:
        import cdepanel
        import PagerColumn
        import PicButton
        import VBox
        from SpritesResourcex import spriteLWHXY
    except ImportError as exc:
        pytest.skip(f"cdepanel not importable here: {exc}")
    img = {}
    for name, w, h, _x, _y in spriteLWHXY:
        pm = QtGui.QPixmap(w, h)
        pm.fill(QtGui.QColor("#808080"))
        img[name] = types.SimpleNamespace(img=pm)
    for g in {id(m.Globals): m.Globals for m in (cdepanel, PagerColumn, PicButton, VBox)}.values():
        monkeypatch.setattr(g, "IMG", img, raising=False)
        monkeypatch.setattr(g, "configdir", str(tmp_path), raising=False)
        monkeypatch.setattr(g, "scalefactor", 2.0, raising=False)
        monkeypatch.setattr(g, "blinkerList", [], raising=False)
    return cdepanel


@pytest.mark.parametrize("on", [True, False])
def test_insert_exit_button_honours_kbdflag(panel_module, monkeypatch, on):
    made = []

    class StubFlag(QtWidgets.QWidget):
        FLAG_W, FLAG_H = 20, 13

        def __init__(self, panel, parent):
            super().__init__(parent)
            made.append(self)
    monkeypatch.setattr(KbdLayout, "KbdFlag", StubFlag)
    hbox = QtWidgets.QWidget()
    hbox.resize(400, 160)
    fake = types.SimpleNamespace(hbox=hbox, opts=types.SimpleNamespace(
        kbdflag=on, exitbuttoncommand="true"))
    panel_module.CdePanel.insertExitButton(fake, fake.opts)
    assert len(made) == (1 if on else 0)
    assert fake.pagerColumn.flag is (made[0] if on else None)
    assert (getattr(fake, "kbdFlag", None) is not None) == on
