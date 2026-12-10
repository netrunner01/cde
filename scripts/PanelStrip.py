#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""The CDE panel minimized: a thin raised strip along the bottom edge, as wide as
the panel and where the panel's bottom edge was.
Left end: the panel menu. Right end: restore the full panel. Resting the pointer on
the rest of the strip unfolds the panel for a peek.
The strip reserves its own height on screen (an X11 strut).
"""
from PyQt5 import QtCore, QtGui, QtWidgets
import Globals


class PanelStrip(QtWidgets.QWidget):
    STRIP = 8       # strip height
    BTN = 26        # end-button width
    HOVER_MS = 350  # resting this long on the strip unfolds the panel for a peek

    def __init__(self, panel):
        super().__init__(None, QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint)
        self.panel = panel
        self.setAttribute(QtCore.Qt.WA_X11NetWmWindowTypeDock)   # sticky, no focus, kept on top
        self.setWindowTitle('CDE panel (minimized)')
        self.setMouseTracking(True)
        # resting on the strip (not on the end buttons) unfolds the panel for a peek;
        # it folds back once the pointer has left it
        self.hoverTimer = QtCore.QTimer(self)
        self.hoverTimer.setSingleShot(True)
        self.hoverTimer.timeout.connect(lambda: self.panel.restoreFromStrip(peek=True))

    # ------------------------------------------------------------ colours
    def _c(self, k):
        return QtGui.QColor(Globals.colorshash['%s_color_%d' % (k, int(self.panel.opts.panelcolor))])

    # ------------------------------------------------------------ geometry
    def targetGeometry(self):
        """The strip's place: the panel's bottom STRIP pixels, so it is always on the
        same screen, at the same x and as wide as the panel that folded into it."""
        g = self.panel.geometry()
        return QtCore.QRect(g.x(), g.y() + g.height() - self.STRIP, g.width(), self.STRIP)

    def relayout(self):
        g = self.targetGeometry()
        self.setFixedSize(g.width(), g.height())
        self.move(g.topLeft())
        self.update()
        QtCore.QTimer.singleShot(0, self.setStrut)

    def strutValues(self):
        """_NET_WM_STRUT_PARTIAL for the strip: the space from the strip's top edge to
        the bottom of the whole X screen (the root window), along the strip's width."""
        g = self.geometry()
        root = QtWidgets.QApplication.primaryScreen().virtualGeometry()
        bottom = max(0, root.y() + root.height() - g.y())
        return [0, 0, 0, bottom, 0, 0, 0, 0, 0, 0, g.x(), g.x() + g.width() - 1]

    def setStrut(self):
        """Reserve the strip at the bottom of the screen, so maximized windows stay
        clear of it (X11 only; fails soft)."""
        try:
            from Xlib import display, Xatom
            d = display.Display()
            try:
                w = d.create_resource_object('window', int(self.winId()))
                partial = self.strutValues()
                w.change_property(d.intern_atom('_NET_WM_STRUT_PARTIAL'), Xatom.CARDINAL, 32, partial)
                w.change_property(d.intern_atom('_NET_WM_STRUT'), Xatom.CARDINAL, 32, partial[:4])
                d.flush()
            finally:
                d.close()
        except Exception as e:
            print('panel strip: strut: ' + repr(e))

    def leftButton(self):
        return QtCore.QRect(0, 0, self.BTN, self.height())

    def rightButton(self):
        return QtCore.QRect(self.width() - self.BTN, 0, self.BTN, self.height())

    def onStrip(self, pos):
        """True on the strip between its end buttons (where resting means: peek)."""
        if self.leftButton().contains(pos) or self.rightButton().contains(pos):
            return False
        return self.rect().contains(pos)

    # ------------------------------------------------------------ drawing
    def _bevel(self, p, r, up=True, n=2):
        ts, bs = self._c('ts'), self._c('bs')
        for i in range(n):
            rr = r.adjusted(i, i, -i, -i)        # QRect right()/bottom() are the last pixel
            p.setPen(ts if up else bs)
            p.drawLine(rr.topLeft(), rr.topRight())
            p.drawLine(rr.topLeft(), rr.bottomLeft())
            p.setPen(bs if up else ts)
            p.drawLine(rr.bottomLeft(), rr.bottomRight())
            p.drawLine(rr.topRight(), rr.bottomRight())

    def paintEvent(self, e):
        p = QtGui.QPainter(self)
        bg = self._c('bg')
        p.fillRect(self.rect(), bg)
        self._bevel(p, self.rect())
        for r, kind in ((self.leftButton(), 'menu'), (self.rightButton(), 'restore')):
            p.fillRect(r.adjusted(1, 1, -1, -1), bg)
            self._bevel(p, r.adjusted(1, 1, -1, -1), n=1)
            p.setPen(self._c('bs'))
            p.setBrush(self._c('bs'))
            cx, cy = r.center().x(), r.center().y() + 1
            if kind == 'restore':       # small up-pointing triangle
                p.drawPolygon(QtGui.QPolygon([QtCore.QPoint(cx - 4, cy + 2), QtCore.QPoint(cx + 4, cy + 2),
                                              QtCore.QPoint(cx, cy - 2)]))
            else:                       # window-menu bar
                p.drawRect(cx - 5, cy - 1, 10, 2)
        p.end()

    # ------------------------------------------------------------ input
    def mousePressEvent(self, e):
        if self.rightButton().contains(e.pos()):
            self.panel.restoreFromStrip()
        elif self.leftButton().contains(e.pos()):
            self.panel.showPanelMenu(self.mapToGlobal(self.leftButton().topLeft()), above=True)
        else:
            super().mousePressEvent(e)

    def leaveEvent(self, e):
        self.hoverTimer.stop()
        super().leaveEvent(e)

    def mouseMoveEvent(self, e):
        if self.onStrip(e.pos()):
            if not self.hoverTimer.isActive():
                self.hoverTimer.start(self.HOVER_MS)
        else:
            self.hoverTimer.stop()
        tip = ''
        if self.rightButton().contains(e.pos()):
            tip = 'Restore the panel'
        elif self.leftButton().contains(e.pos()):
            tip = 'Panel menu'
        self.setToolTip(tip)
        super().mouseMoveEvent(e)


class FoldOverlay(QtWidgets.QWidget):
    """Stand-in for the panel while it folds: a snapshot drawn at a shrinking height
    with its top border kept on the moving top edge, so the frame stays intact."""
    def __init__(self):
        super().__init__(None, QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint
                         | QtCore.Qt.X11BypassWindowManagerHint)
        self.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)
        self.pm, self.k, self.x0, self.bottom = None, 0, 0, 0

    def setup(self, pm, k, x, bottom):
        """pm: the panel snapshot; k: its top border height; x, bottom: where the
        panel's left and bottom edges are (the overlay grows and shrinks upwards)."""
        self.pm, self.k, self.x0, self.bottom = pm, k, x, bottom

    def setH(self, h):
        h = max(self.k + 1, int(h))
        self.setGeometry(self.x0, self.bottom - h, self.pm.width(), h)
        self.repaint()

    def paintEvent(self, e):
        p = QtGui.QPainter(self)
        W, H, h = self.pm.width(), self.pm.height(), self.height()
        k = min(self.k, h)
        p.drawPixmap(0, 0, self.pm, 0, 0, W, k)                     # top border, riding the edge
        p.drawPixmap(0, k, self.pm, 0, H - (h - k), W, h - k)       # the rest, from the bottom up
        p.end()
