#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Arthur Clark (netrunner01)
# Based on the CDE/Motif theme by Jos van Riswick, used with permission.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
#CUSTOM PAINTER CLASS WITH CENTER PIXMAP 
#zie PicButton.py
#import signal
#signal.signal(signal.SIGINT, signal.SIG_DFL)
#import sys
from PyQt5 import QtCore, QtGui, QtWidgets

# Icons are pixel art at a native size (mostly 48 px). Resampling them to an
# arbitrary panel size blurs them (bilinear) or gives uneven pixels (nearest).
# crisp_size keeps the native size or a whole multiple when the target is
# within _CRISP_TOL of one. Otherwise crisp_pixmap doubles pixels up to the
# next whole multiple and area-averages down from there ("sharp bilinear"),
# which keeps edges sharp with even pixels. Results are cached.
_CRISP_TOL = 0.08
_crisp_cache = {}

def crisp_size(wp, hp, tw, th):
    """Size to actually draw a wp x hp icon asked to fill tw x th."""
    if wp <= 0 or hp <= 0 or tw <= 0 or th <= 0:
        return tw, th
    f = min(float(tw) / wp, float(th) / hp)
    k = max(1, int(round(f)))
    if abs(f - k) <= _CRISP_TOL * f:
        return wp * k, hp * k
    return tw, th

def crisp_pixmap(pixmap, tw, th):
    wp, hp = pixmap.width(), pixmap.height()
    if (tw, th) == (wp, hp) or wp <= 0 or hp <= 0 or tw <= 0 or th <= 0:
        return pixmap
    key = (pixmap.cacheKey(), tw, th)
    hit = _crisp_cache.get(key)
    if hit is not None:
        return hit
    if tw > wp or th > hp:
        k = max(-(-tw // wp), -(-th // hp))
        out = pixmap.scaled(wp * k, hp * k, QtCore.Qt.IgnoreAspectRatio, QtCore.Qt.FastTransformation)
        if (wp * k, hp * k) != (tw, th):
            out = out.scaled(tw, th, QtCore.Qt.IgnoreAspectRatio, QtCore.Qt.SmoothTransformation)
    else:
        out = pixmap.scaled(tw, th, QtCore.Qt.IgnoreAspectRatio, QtCore.Qt.SmoothTransformation)
    if len(_crisp_cache) > 512:
        _crisp_cache.clear()
    _crisp_cache[key] = out
    return out

def draw_crisp(painter, x, y, w, h, pixmap):
    """Draw pixmap centred in the box (x, y, w, h) at crisp_size, 1:1 on whole pixels."""
    dw, dh = crisp_size(pixmap.width(), pixmap.height(), int(round(w)), int(round(h)))
    dx = int(round(x + (w - dw) / 2.0))
    dy = int(round(y + (h - dh) / 2.0))
    QtGui.QPainter.drawPixmap(painter, dx, dy, crisp_pixmap(pixmap, dw, dh))

class JosQPainter(QtGui.QPainter):
    def __init__(self, parent=None):
        super(JosQPainter, self).__init__(parent)
    
    def drawPixmapCenter(self, rect, iconsizefac, pixmap):
        w = rect.width()
        h = rect.height()
        wp = pixmap.size().width()
        hp = pixmap.size().height()
        
        if hp == 0:
            return
            
        # Choose iconsizefac such that for non-scaled panel height, the icon 
        # is also not scaled and displayed at its own size. Then no softening 
        # but crisp pixels
        hpn = h * iconsizefac  # new h for the pixmap, frac portion of rect height
        wpn = float(wp) / hp * hpn  # new w for pixmap preserve aspect
        dxn = (w - wpn) / 2.0  # offsets for centering
        dyn = (h - hpn) / 2.0
        draw_crisp(self, dxn, dyn, wpn, hpn, pixmap)
    
    def drawPixmapLeft(self, rect, leftmarginfrac, heightfrac, yoffsetfrac, pixmap):
        w = rect.width()
        h = rect.height()
        wp = pixmap.size().width()
        hp = pixmap.size().height()
        
        if hp == 0:
            return
            
        hpn = h * heightfrac  # new h for the pixmap, frac portion of rect height
        wpn = float(wp) / hp * hpn  # new w for pixmap preserve aspect
        dxn = float(w) * leftmarginfrac
        dyn = (h - hpn) / 2.0 + h * yoffsetfrac
        draw_crisp(self, dxn, dyn, wpn, hpn, pixmap)

# MAKE TEST WIDGET WHEN THIS FILE IS RUN AS PROGRAM
class Test(QtWidgets.QWidget):
    def __init__(self):
        super(Test, self).__init__()
        self.initUI()
    
    def initUI(self):
        self.show()
    
    def paintEvent(self, event):
        painter = JosQPainter(self)
        # painter.drawPixmapCenter(event.rect(), QtGui.QPixmap("terminal.xpm"))
        # painter.drawPixmapCenter(event.rect(), QtGui.QPixmap("createdIcon.png"))


def main():
    import sys
    app = QtWidgets.QApplication(sys.argv)
    test = Test()
    test.show()
    test.resize(100, 100)
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
