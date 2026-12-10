#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""The folded panel (PanelStrip.py): the strip's place, strut and hit areas, and the
fold overlay.

Runs offscreen (QT_QPA_PLATFORM=offscreen) on a stand-in panel, no window manager
needed. The fold animation, the peek timeout and the strut as a window manager sees
it are checked by hand in an X session.
"""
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
    """What PanelStrip uses of the panel: its geometry, opts, and the
    calls they make back into it (recorded here)."""
    def __init__(self, x, y, w, h):
        super().__init__()
        self.opts = types.SimpleNamespace(panelcolor=5)
        self.calls = []
        self.setGeometry(x, y, w, h)

    def restoreFromStrip(self, peek=False):
        self.calls.append(("restore", peek))

    def showPanelMenu(self, pos=None, above=False):
        self.calls.append(("menu", above))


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
