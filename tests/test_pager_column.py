#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""The column right of the pager (PagerColumn.py): without a flag the busy cell and
EXIT paint exactly as upstream; with one, where the busy light and the flag go,
EXIT's label position, and that the cells paint from the sprites they are meant to
use.

Runs offscreen (QT_QPA_PLATFORM=offscreen) with stand-in sprites; no X server or
window manager needed. The look next to the real lock column is checked by hand.
"""
import os
import sys
import types

import pytest

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "scripts"))

pytest.importorskip("PyQt5")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from PyQt5 import QtGui, QtWidgets  # noqa: E402

try:
    import PagerColumn  # noqa: E402
except ImportError as exc:  # pragma: no cover - depends on the host
    pytest.skip(f"app Qt deps not importable here: {exc}", allow_module_level=True)

#: stand-in sprites, one flat colour each, at the real sprite sizes
SPRITES = {
    "hddlight": (33, 38, "#202020"), "hddlighthi": (33, 38, "#00ff00"),
    "hddlightempty": (33, 38, "#808080"),
    "exitbutton": (33, 39, "#ff0000"), "exitbuttonpressed": (33, 39, "#aa0000"),
    "exitbuttonempty": (33, 39, "#0000ff"), "exitbuttonemptypressed": (33, 39, "#0000aa"),
}


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def sprites(app, monkeypatch, tmp_path):
    img = {}
    for name, (w, h, col) in SPRITES.items():
        pm = QtGui.QPixmap(w, h)
        pm.fill(QtGui.QColor(col))
        img[name] = types.SimpleNamespace(img=pm)
    import PicButton
    # the characterization tests swap the Globals module: set it where it is read
    for g in {id(m.Globals): m.Globals for m in (PagerColumn, PicButton)}.values():
        monkeypatch.setattr(g, "IMG", img, raising=False)
        monkeypatch.setattr(g, "configdir", str(tmp_path), raising=False)
    return img


class Cell(QtWidgets.QWidget):
    """A busy or EXIT cell stand-in: just geometry (and EXIT's label_top)."""
    blinkOn = False
    relaid = False

    def lit(self):
        return self.blinkOn
    def __init__(self, parent, x, y, w, h, label_top=None):
        super().__init__(parent)
        self.setGeometry(x, y, w, h)
        self._lt = label_top

    def label_top(self):
        return self._lt


class Flag(QtWidgets.QWidget):
    FLAG_W, FLAG_H = 20, 13


def column(fac, flag=False):
    """A VBox stand-in with the busy cell and EXIT stacked at scale `fac`."""
    vbox = QtWidgets.QWidget()
    vbox.resize(round(33 * fac), round(120 * fac))
    by = round(4 * fac)
    busy = Cell(vbox, 0, by, round(33 * fac), round(38 * fac))
    ey = by + round(38 * fac)
    exitb = Cell(vbox, 0, ey, round(33 * fac), round(39 * fac), label_top=9 * fac)
    f = Flag(vbox) if flag else None
    col = PagerColumn.Column(vbox, busy, exitb, f)
    col.place()
    return vbox, busy, exitb, f, col


@pytest.mark.parametrize("fac", [1.0, 2.0, 2.5])
def test_no_flag_no_relayout(app, fac):
    """Without a flag nothing is re-laid: no overlay light, the cells paint as upstream."""
    vbox, busy, exitb, _, col = column(fac)
    assert col.light.isHidden()
    assert not busy.relaid and not exitb.relaid


@pytest.mark.parametrize("fac", [1.0, 2.0, 2.5])
def test_light_on_centre_line_between_flag_and_exit_label(app, fac):
    vbox, busy, exitb, flag, col = column(fac, flag=True)
    assert busy.relaid and exitb.relaid and not col.light.isHidden()
    g = col.light.geometry()
    x0, y0, x1, y1 = PagerColumn.LIGHT
    assert g.width() == round((x1 - x0) * fac)
    assert abs(g.center().x() + 0.5 - PagerColumn.CENTER_X * fac) <= 1
    assert g.top() >= flag.geometry().bottom()
    assert g.bottom() < exitb.y() + exitb.label_top()


@pytest.mark.parametrize("fac", [1.0, 2.0])
def test_flag_level_with_lock_and_light_below_it(app, fac):
    vbox, busy, exitb, flag, col = column(fac, flag=True)
    fg, lg = flag.geometry(), col.light.geometry()
    assert fg.width() == round(Flag.FLAG_W * fac) + 2
    assert fg.height() == round(Flag.FLAG_H * fac) + 2
    assert abs((fg.top() + fg.height() / 2) - (busy.y() + PagerColumn.FLAG_CY * fac)) <= 1
    assert abs((fg.left() + fg.width() / 2) - PagerColumn.CENTER_X * fac) <= 1
    assert lg.top() >= fg.bottom()
    assert lg.bottom() < exitb.y() + exitb.label_top()


def test_hidden_flag_counts_as_no_flag(app):
    vbox, busy, exitb, flag, col = column(2.0, flag=True)
    flag.hide()
    col.place()
    assert col.light.isHidden()
    assert not busy.relaid and not exitb.relaid


def test_flag_showing_or_hiding_relays_the_column(sprites):
    """Column re-places by itself (event filter) when the flag shows or hides."""
    vbox, busy, exitb, flag, col = column(2.0, flag=True)
    vbox.show()
    QtWidgets.QApplication.processEvents()
    with_flag = col.light.geometry()
    assert col.light.isVisible()
    flag.hide()
    QtWidgets.QApplication.processEvents()
    assert not col.light.isVisible()
    assert not busy.relaid and not exitb.relaid
    flag.show()
    QtWidgets.QApplication.processEvents()
    assert col.light.isVisible() and busy.relaid and exitb.relaid
    assert col.light.geometry() == with_flag
    vbox.hide()


def test_place_waits_for_layout(app):
    vbox = QtWidgets.QWidget()
    busy = Cell(vbox, 0, 0, 33, 0)
    exitb = Cell(vbox, 0, 0, 33, 39, label_top=9)
    col = PagerColumn.Column(vbox, busy, exitb, Flag(vbox))
    before = col.light.geometry()
    col.place()                       # no height yet: nothing moves, nothing raises
    assert col.light.geometry() == before


def _pixel(widget, x, y):
    img = widget.grab().toImage()
    return img.pixelColor(x, y).name()


def _image(widget):
    return widget.grab().toImage().convertToFormat(QtGui.QImage.Format_ARGB32)


def test_not_relaid_cells_paint_as_upstream(sprites):
    """Without a flag, BusyCell and ExitButton paint pixel for pixel what upstream's
    PicButtonBlink('hddlight', 'hddlighthi') and PicButtonCommand('exitbutton') do."""
    from PicButton import PicButtonBlink
    from PicButtonCommand import PicButtonCommand
    # real-size sprites with structure, so a shifted or partial paint would show
    for name in ("hddlight", "hddlighthi", "exitbutton", "exitbuttonpressed"):
        pm = sprites[name].img
        p = QtGui.QPainter(pm)
        p.fillRect(3, 9, 20, 12, QtGui.QColor("#ffff00"))
        p.end()
    parent = QtWidgets.QWidget()
    opts = types.SimpleNamespace()
    pairs = [
        (PagerColumn.BusyCell([], "hddlight", "hddlighthi", opts, parent),
         PicButtonBlink([], "hddlight", "hddlighthi", opts, parent), 38),
        (PagerColumn.ExitButton("exitbutton", "exitbuttonpressed", "", "true", opts, parent),
         PicButtonCommand("exitbutton", "exitbuttonpressed", "", "true", opts, parent), 39),
    ]
    for ours, theirs, h in pairs:
        for w in (ours, theirs):
            if hasattr(w, "timer"):
                w.timer.stop()
            w.setGeometry(0, 0, 66, 2 * h)
        assert not ours.relaid
        assert _image(ours) == _image(theirs)
    busy, upstream_busy = pairs[0][0], pairs[0][1]
    busy.blinkOn = upstream_busy.blinkOn = True
    assert _image(busy) == _image(upstream_busy)


def test_exit_button_label_shifted_onto_centre_line(sprites):
    parent = QtWidgets.QWidget()
    b = PagerColumn.ExitButton("exitbutton", "exitbuttonpressed", "", "true", types.SimpleNamespace(), parent)
    b.relaid = True
    b.setGeometry(0, 0, 66, 78)                 # scale 2
    assert b.scale() == 2.0
    assert b.label_top() == 18.0
    x0, x1 = b.LABEL_X
    # the empty button around the label, the label rows from the EXIT sprite
    assert _pixel(b, 1, 1) == "#0000ff"
    assert _pixel(b, (x0 + b.SHIFT_X) * 2 + 1, 20) == "#ff0000"
    # the label moved left: its old right edge column is the empty button now
    assert _pixel(b, (x1 + b.SHIFT_X) * 2 + 1, 20) == "#0000ff"


def test_busy_cell_paints_empty_and_light_follows_blink(sprites):
    vbox = QtWidgets.QWidget()
    vbox.resize(33, 120)
    busy = PagerColumn.BusyCell([], "hddlight", "hddlighthi", types.SimpleNamespace(), vbox)
    busy.timer.stop()
    busy.setGeometry(0, 0, 33, 38)
    exitb = Cell(vbox, 0, 38, 33, 39, label_top=9)
    col = PagerColumn.Column(vbox, busy, exitb, Flag(vbox))
    col.place()
    assert busy.relaid
    busy.blinkOn = True
    assert _pixel(busy, 16, 16) == "#808080"   # re-laid: never the lit sprite
    busy.blinkOn = False
    assert _pixel(col.light, 1, 1) == "#202020"
    busy.blinkOn = True
    assert _pixel(col.light, 1, 1) == "#00ff00"
