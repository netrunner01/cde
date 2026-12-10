#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""The column right of the pager (busy light and EXIT). While a widget is shown
level with the lock (the keyboard layout flag, KbdLayout.py), the column is re-laid
to mirror the lock column on the pager's left: the widget level with the lock, EXIT
level with the cell under the lock, and the busy light between them, just above
EXIT's label, all on the column's centre line. Without such a widget the busy cell
and EXIT paint their sprites exactly as upstream PicButtonBlink/PicButtonCommand do.

Re-laid, the busy cell is drawn without its light (sprite hddlightempty) and the light
is a small overlay cut from the hddlight/hddlighthi sprites, so it can sit across the
two sprite cells. EXIT is drawn as the empty button plus the label rows of the EXIT
sprite, moved onto the column's centre line. Positions are in sprite pixels (busy
cell 33x38, EXIT cell 33x39), scaled with the panel.
"""
from PyQt5 import QtCore, QtGui, QtWidgets
import Globals
from PicButton import PicButtonBlink
from PicButtonCommand import PicButtonCommand

CENTER_X = 14          # the column's centre line (the busy light's centre in its sprite)
FLAG_CY = 18           # the lock's centre row in its 38-row cell
LIGHT = (2, 13, 26, 19)    # the light in the hddlight sprites: x0, y0, x1, y1


class BusyCell(PicButtonBlink):
    """The busy light's cell. Not re-laid it paints as PicButtonBlink; re-laid it
    paints without the light (drawn by BusyLight). Either way it blinks and a click
    clears the busy list, as PicButtonBlink does."""
    light = None
    relaid = False

    def lit(self):
        return self.isDown() or self.blinkOn       # as PicButtonBlink

    def paintEvent(self, event):
        if not self.relaid:
            return super().paintEvent(event)
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        p.drawPixmap(self.rect(), Globals.IMG['hddlightempty'].img)
        p.end()
        if self.light is not None:
            self.light.update()


class BusyLight(QtWidgets.QWidget):
    """The light of the busy cell, placed by Column."""
    def __init__(self, busy, parent):
        super().__init__(parent)
        self.busy = busy
        busy.light = self
        self.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        self.hide()                     # shown by Column while the column is re-laid

    def paintEvent(self, event):
        src = Globals.IMG['hddlighthi' if self.busy.lit() else 'hddlight'].img
        k = src.height() / 38.0
        x0, y0, x1, y1 = LIGHT
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        p.drawPixmap(QtCore.QRectF(self.rect()), src, QtCore.QRectF(x0 * k, y0 * k, (x1 - x0) * k, (y1 - y0) * k))
        p.end()


class ExitButton(PicButtonCommand):
    """EXIT. Not re-laid it paints as PicButtonCommand. Re-laid it is drawn as the
    empty button plus the label rows of the EXIT sprite, moved SHIFT_X sprite pixels
    sideways onto the column's centre line. label_top() tells Column where the label
    starts."""
    relaid = False
    SPRITE_H = 39
    LABEL = (9, 26)      # rows of the label in the 33x39 exitbutton sprites
    LABEL_X = (4, 28)    # and its columns
    SHIFT = 0            # sprite px to lower the label; at 0 it stays level with the lock column
    SHIFT_X = -2         # label centre column 16 -> 14, the column's (and busy light's) centre

    def scale(self):
        return self.height() / float(self.SPRITE_H) if self.height() > 0 else 1.0

    def label_top(self):
        """y of the top of the label, in this widget."""
        return (self.LABEL[0] + self.SHIFT) * self.scale()

    def paintEvent(self, event):
        if not self.relaid:
            return super().paintEvent(event)
        down = self.isDown() or self.isChecked()
        lab = Globals.IMG['exitbuttonpressed' if down else 'exitbutton'].img
        empty = Globals.IMG['exitbuttonemptypressed' if down else 'exitbuttonempty'].img
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        p.drawPixmap(self.rect(), empty)
        k = lab.height() / float(self.SPRITE_H)
        y0, y1 = self.LABEL
        x0, x1 = self.LABEL_X
        src = QtCore.QRectF(x0 * k, y0 * k, (x1 - x0) * k, (y1 - y0) * k)
        f = self.scale()
        dst = QtCore.QRectF(int((x0 + self.SHIFT_X) * f + 0.5), int((y0 + self.SHIFT) * f + 0.5),
                            (x1 - x0) * f, (y1 - y0) * f)
        p.drawPixmap(dst, lab, src)
        p.end()


class Column(QtCore.QObject):
    """Re-lays the column while the flag is shown: places the flag and the light in
    the column's VBox. A flag that is hidden (no keyboard layouts known) counts as no
    flag, and with no flag the busy cell and EXIT look as upstream."""
    def __init__(self, vbox, busy, exitb, flag=None):
        super().__init__(vbox)
        self.vbox, self.busy, self.exitb, self.flag = vbox, busy, exitb, flag
        self.light = BusyLight(busy, vbox)
        vbox.installEventFilter(self)
        if flag is not None:
            flag.installEventFilter(self)
        QtCore.QTimer.singleShot(0, self.place)

    def eventFilter(self, o, e):
        if o is self.vbox and e.type() in (QtCore.QEvent.Resize, QtCore.QEvent.Show):
            QtCore.QTimer.singleShot(0, self.place)      # after VBox has moved its buttons
        elif o is self.flag and e.type() in (QtCore.QEvent.ShowToParent, QtCore.QEvent.HideToParent):
            QtCore.QTimer.singleShot(0, self.place)      # the light moves up or down
        return False

    def relaid(self):
        return self.flag is not None and not self.flag.isHidden()

    def place(self):
        b, x = self.busy, self.exitb
        on = self.relaid()
        for w in (b, x):
            if getattr(w, 'relaid', on) != on:
                w.relaid = on
                w.update()
        self.light.setVisible(on)
        if not on or b.height() <= 0 or x.height() <= 0:
            return
        fac = b.height() / 38.0
        cx = b.x() + CENTER_X * fac
        fw = round(self.flag.FLAG_W * fac) + 2              # + its 1px frame
        fh = round(self.flag.FLAG_H * fac) + 2
        fy = round(b.y() + FLAG_CY * fac - fh / 2)
        self.flag.setGeometry(int(round(cx - fw / 2)), fy, fw, fh)
        self.flag.raise_()
        top = fy + fh
        x0, y0, x1, y1 = LIGHT
        lw, lh = round((x1 - x0) * fac), max(1, round((y1 - y0) * fac))
        cy = (top + x.y() + x.label_top()) / 2
        self.light.setGeometry(int(round(cx - lw / 2)), int(round(cy - lh / 2)), lw, lh)
        self.light.raise_()
