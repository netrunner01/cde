#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""The folded panel (PanelStrip.py): the strip's place, strut and hit areas, the fold
overlay, the push-pin under the lock, and the peek's fold-back (CdePanel._peekCheck).

Runs offscreen (QT_QPA_PLATFORM=offscreen) on stand-in panels, no window manager
needed. The fold animation and the strut as a window manager sees it are checked by
hand in an X session.
"""
import ast
import os
import sys
import types

import pytest

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "scripts"))

pytest.importorskip("PyQt5")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from PyQt5 import QtCore, QtGui, QtWidgets  # noqa: E402

try:
    import Globals  # noqa: E402
    import PanelStrip  # noqa: E402
except ImportError as exc:  # pragma: no cover - depends on the host
    pytest.skip(f"app Qt deps not importable here: {exc}", allow_module_level=True)

BG, TS, BS = "#aeb2c3", "#e3e5ec", "#4d505f"


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def palette(monkeypatch):
    monkeypatch.setattr(Globals, "colorshash",
                        {"bg_color_5": BG, "ts_color_5": TS, "bs_color_5": BS}, raising=False)


class FakePanel(QtWidgets.QWidget):
    """What PanelStrip and PinButton use of the panel: its geometry, opts, and the
    calls they make back into it (recorded here)."""
    def __init__(self, x, y, w, h):
        super().__init__()
        self.opts = types.SimpleNamespace(panelcolor=5, panelsticky=False)
        self.calls = []
        self.setGeometry(x, y, w, h)

    def restoreFromStrip(self, peek=False):
        self.calls.append(("restore", peek))

    def showPanelMenu(self, pos=None, above=False):
        self.calls.append(("menu", above))

    def saveAll(self, delay=3000):
        self.calls.append(("save",))


def _press(widget, x, y):
    ev = QtGui.QMouseEvent(QtCore.QEvent.MouseButtonPress, QtCore.QPointF(x, y),
                           QtCore.Qt.LeftButton, QtCore.Qt.LeftButton, QtCore.Qt.NoModifier)
    widget.mousePressEvent(ev)


def _move(widget, x, y):
    ev = QtGui.QMouseEvent(QtCore.QEvent.MouseMove, QtCore.QPointF(x, y),
                           QtCore.Qt.NoButton, QtCore.Qt.NoButton, QtCore.Qt.NoModifier)
    widget.mouseMoveEvent(ev)


# ---------------------------------------------------------------- the strip
def test_strip_sits_on_the_panels_bottom_edge(app, palette):
    """Same x, same width, same bottom edge as the panel: the strip and the panel
    agree on where the panel is, whatever the screen layout."""
    panel = FakePanel(130, 515, 1032, 85)
    strip = PanelStrip.PanelStrip(panel)
    strip.relayout()
    assert strip.geometry() == QtCore.QRect(130, 600 - PanelStrip.PanelStrip.STRIP,
                                            1032, PanelStrip.PanelStrip.STRIP)


def test_strut_reserves_from_strip_top_to_screen_bottom(app, palette):
    root = QtWidgets.QApplication.primaryScreen().virtualGeometry()
    S = PanelStrip.PanelStrip.STRIP
    panel = FakePanel(200, root.y() + root.height() - 85, 900, 85)
    strip = PanelStrip.PanelStrip(panel)
    strip.relayout()
    v = strip.strutValues()
    assert len(v) == 12
    assert v[:4] == [0, 0, 0, S]
    assert v[10:] == [200, 200 + 900 - 1]       # bottom_start_x, bottom_end_x
    assert v[4:10] == [0] * 6


def test_strip_hit_areas_and_clicks(app, palette):
    panel = FakePanel(0, 515, 1000, 85)
    strip = PanelStrip.PanelStrip(panel)
    strip.relayout()
    W, BTN = strip.width(), PanelStrip.PanelStrip.BTN
    assert strip.leftButton().contains(QtCore.QPoint(3, 4))
    assert strip.rightButton().contains(QtCore.QPoint(W - 3, 4))
    assert not strip.onStrip(QtCore.QPoint(3, 4))
    assert not strip.onStrip(QtCore.QPoint(W - 3, 4))
    assert strip.onStrip(QtCore.QPoint(W // 2, 4))
    assert strip.onStrip(QtCore.QPoint(BTN, 0))
    assert not strip.onStrip(QtCore.QPoint(W // 2, 8))      # below the strip

    _press(strip, W - 3, 4)
    _press(strip, 3, 4)
    assert panel.calls == [("restore", False), ("menu", True)]


def test_resting_on_the_strip_peeks(app, palette):
    panel = FakePanel(0, 515, 1000, 85)
    strip = PanelStrip.PanelStrip(panel)
    strip.relayout()
    _move(strip, 500, 4)
    assert strip.hoverTimer.isActive()
    assert strip.hoverTimer.interval() == PanelStrip.PanelStrip.HOVER_MS
    _move(strip, 3, 4)                      # onto the menu end: no peek
    assert not strip.hoverTimer.isActive()
    assert strip.toolTip() == "Panel menu"
    _move(strip, 500, 4)
    strip.hoverTimer.timeout.emit()
    assert panel.calls == [("restore", True)]


def test_strip_paints_in_the_panel_colour(app, palette):
    panel = FakePanel(0, 515, 400, 85)
    strip = PanelStrip.PanelStrip(panel)
    strip.relayout()
    img = strip.grab().toImage()
    assert img.pixelColor(200, 4) == QtGui.QColor(BG)         # body
    assert img.pixelColor(200, 0) == QtGui.QColor(TS)         # raised: light top edge
    assert img.pixelColor(200, 7) == QtGui.QColor(BS)         # dark bottom edge, last row
    assert img.pixelColor(399, 4) == QtGui.QColor(BS)         # the right edge too


# ---------------------------------------------------------------- fold overlay
def test_fold_overlay_keeps_the_top_border_on_the_moving_edge(app):
    pm = QtGui.QPixmap(200, 85)
    pm.fill(QtGui.QColor("#202020"))
    p = QtGui.QPainter(pm)
    p.fillRect(0, 0, 200, 4, QtGui.QColor("#ff0000"))            # the top border
    p.fillRect(0, 81, 200, 4, QtGui.QColor("#00ff00"))           # the bottom edge
    p.end()
    ov = PanelStrip.FoldOverlay()
    ov.setup(pm, 4, 10, 600)
    ov.setH(30)
    assert ov.geometry() == QtCore.QRect(10, 570, 200, 30)
    img = ov.grab().toImage()
    assert img.pixelColor(100, 0) == QtGui.QColor("#ff0000")
    assert img.pixelColor(100, 29) == QtGui.QColor("#00ff00")
    assert img.pixelColor(100, 15) == QtGui.QColor("#202020")
    ov.setH(1)                                  # never thinner than the border + 1
    assert ov.geometry() == QtCore.QRect(10, 595, 200, 5)


# ---------------------------------------------------------------- push-pin
def test_pin_pixels_upright_when_pinned_lying_when_not():
    up, lying = PanelStrip.pin_pixels(True), PanelStrip.pin_pixels(False)
    assert up and lying and up != lying
    assert set(up.values()) <= set("Wgk#sT") and set(lying.values()) <= set("Wgk#sT")
    ys = [y for (x, y) in up]
    xs = [x for (x, y) in up]
    assert max(ys) - min(ys) > max(xs) - min(xs)            # upright: taller than wide
    ys = [y for (x, y) in lying]
    xs = [x for (x, y) in lying]
    assert max(xs) - min(xs) > max(ys) - min(ys)            # lying: wider than tall


@pytest.mark.parametrize("s", [1.0, 1.1, 1.65, 2.2])
def test_pin_needle_is_one_pixel_wide(s):
    flange_bottom = 2.4 * s
    up = PanelStrip.pin_pixels(True, s)
    needle = [(x, y) for (x, y), c in up.items() if y > flange_bottom + 0.5 and c == "#"]
    assert needle and {x for x, y in needle} == {0}
    lying = PanelStrip.pin_pixels(False, s)
    needle = [(x, y) for (x, y), c in lying.items() if x < -flange_bottom - 0.5 and c == "#"]
    assert needle and {y for x, y in needle} == {0}
    # stuck in: the pinned needle shows less of itself than the lying one
    assert max(y for x, y in up) - flange_bottom < -min(x for x, y in lying) - flange_bottom


@pytest.fixture
def lockcell(monkeypatch, palette, tmp_path):
    pm = QtGui.QPixmap(34, 39)
    pm.fill(QtGui.QColor(BG))
    monkeypatch.setattr(Globals, "IMG", {"lockbottom": types.SimpleNamespace(img=pm)}, raising=False)
    monkeypatch.setattr(Globals, "configdir", str(tmp_path), raising=False)
    return pm


def test_pin_sprite_draws_the_pin_into_the_cell(app, lockcell):
    a = PanelStrip.pin_sprite(lockcell, True, 5, 51, 59)
    b = PanelStrip.pin_sprite(lockcell, False, 5, 51, 59)
    assert (a.width(), a.height()) == (51, 59)
    assert a.toImage() != b.toImage()
    assert a.toImage() != lockcell.scaled(51, 59).toImage()


def test_pin_button_toggles_and_saves_panelsticky(app, lockcell):
    panel = FakePanel(0, 0, 100, 85)
    pin = PanelStrip.PinButton(panel, panel.opts, None)
    assert not pin.isChecked()
    assert pin.toolTip().startswith("Pin:")
    pin.setChecked(True)
    assert panel.opts.panelsticky is True
    assert panel.calls == [("save",)]
    assert pin.toolTip().startswith("Pinned")
    pin.resize(51, 59)
    pin.grab()                                  # paints without raising
    pin.setChecked(False)
    assert panel.opts.panelsticky is False

    panel.opts.panelsticky = True               # a saved pinned state comes back pinned
    assert PanelStrip.PinButton(panel, panel.opts, None).isChecked()


def test_panelsticky_survives_a_config_round_trip(tmp_path):
    from Opts import Opts
    o = Opts()
    o.panelcolor = 5
    o.panelsticky = True
    f = str(tmp_path / "config")
    o.save(f)
    back = Opts()
    back.load(f)
    assert back.panelsticky is True


def test_panelsticky_has_a_default():
    """An older config file without the key gets it from CdePanel's defaultopts."""
    src = open(os.path.join(SCRIPTS, "cdepanel.py"), encoding="utf-8").read()
    found = [n for n in ast.walk(ast.parse(src))
             if isinstance(n, ast.Assign) and len(n.targets) == 1
             and isinstance(n.targets[0], ast.Attribute) and n.targets[0].attr == "panelsticky"
             and isinstance(n.targets[0].value, ast.Name) and n.targets[0].value.id == "defaultopts"]
    assert len(found) == 1 and isinstance(found[0].value, ast.Constant) and found[0].value.value is False


# ---------------------------------------------------------------- peek fold-back
class PeekStub:
    """What CdePanel._peekCheck uses of the panel, with the pointer far outside it."""
    def __init__(self, app):
        self.opts = types.SimpleNamespace(panelsticky=False)
        self._peek, self._peekOut, self._folding = True, 0, False
        self._peekTimer = QtCore.QTimer()
        self._peekTimer.start(300)
        self.folded = 0

    def isVisible(self):
        return True

    def frameGeometry(self):
        return QtCore.QRect()                   # empty: the pointer is never inside

    def minimizePanel(self):
        self.folded += 1


@pytest.fixture
def peek_check(app):
    try:
        import cdepanel
    except ImportError as exc:  # pragma: no cover - depends on the host
        pytest.skip(f"cdepanel not importable here: {exc}")
    return cdepanel.CdePanel._peekCheck


def test_peek_folds_back_after_about_ten_seconds_outside(peek_check, app):
    panel = PeekStub(app)
    for _ in range(33):
        peek_check(panel)
    assert panel.folded == 0
    peek_check(panel)
    assert panel.folded == 1 and not panel._peekTimer.isActive()


def test_unpinning_a_peeked_panel_brings_the_fold_back_back(peek_check, app):
    """Pinned while peeking: the panel stays open. Unpinned again: it folds back ~10 s
    later, as if it had never been pinned."""
    panel = PeekStub(app)
    for _ in range(20):
        peek_check(panel)
    panel.opts.panelsticky = True
    for _ in range(100):
        peek_check(panel)
    assert panel.folded == 0 and panel._peek and panel._peekTimer.isActive()
    panel.opts.panelsticky = False
    for _ in range(33):
        peek_check(panel)
    assert panel.folded == 0                    # a fresh ~10 s after unpinning
    peek_check(panel)
    assert panel.folded == 1
