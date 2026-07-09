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
        QtGui.QPainter.drawPixmap(self, int(dxn), int(dyn), int(wpn), int(hpn), pixmap)
    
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
        QtGui.QPainter.drawPixmap(self, int(dxn), int(dyn), int(wpn), int(hpn), pixmap)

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
