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
import sys
import signal
from PyQt5 import QtGui, QtCore, QtWidgets 
import re
from functools import partial
from colors import hsv, hex
import Globals
import ui_Help
import WorkspaceFuncs
import os
from pprint import pprint
from ColorDialog import ColorDialog
#!/usr/bin/python3
# -*- coding: utf-8 -*-
# pyuic4 ui_ColorDialog.ui -o ui_ColorDialog.py
# 
# cb .jos https://github.com/mattrobenolt/colors.py/blob/master/colors/base.py
#
signal.signal(signal.SIGINT, signal.SIG_DFL)
# QString removed in PyQt5 - use str instead
#Qtdesigner file dont edit:


class HelpDialog(QtWidgets.QDialog, ui_Help.Ui_Dialog):
    def __init__(self,mainwindow):
        super(self.__class__, self).__init__()
        #from ui_Help:
        self.updateThemeDelay=100
        self.applyStyleSheetDelay=500
        self.setupUi(self)  
        self.mainwindow=mainwindow
        self.oldbgcol=None

        self.updateStyleSheet()
        self.delayedApplyStyleSheet(delay=self.applyStyleSheetDelay)

        #TAB 5 EDIT CONFIG ##############################################
        configstr=str("")
        self.helpText.setReadOnly(True)
        self.helpText.appendPlainText(configstr)
        with open(Globals.helptxt, 'r', encoding='utf-8') as f:lines=f.read()
        self.helpText.appendPlainText(lines)
        self.helpText.moveCursor(QtGui.QTextCursor.Start)

        self.openSettings.clicked.connect(self.mainwindow.openConfigDialog)
        self.closeHelp.clicked.connect(self.close)


        #myTextEdit -> moveCursor (QTextCursor::Start) ;
#myTextEdit -> ensureCursorVisible() ;

#hier



    def updateStyleSheet(self):
        for i in range(Globals.ncolorstosave):
            n=i+1
            bgcol=Globals.colorshash['bg_color_'+str(n)]

        background6=Globals.colorshash['bg_color_6']
        foreground6=Globals.colorshash['fg_color_6']
        background4=Globals.colorshash['bg_color_4']
        foreground4=Globals.colorshash['fg_color_4']
        ts_gen=Globals.colorshash['ts_color_5']
        bs_gen=Globals.colorshash['bs_color_5']
        fg_gen=Globals.colorshash['fg_color_5']
        bg_gen=Globals.colorshash['bg_color_5']
        sel_gen=Globals.colorshash['sel_color_5']
        font=Globals.font
        fontStyle=Globals.fontStyle
        fontSize=Globals.fontSize
        #updated gtk styles dont for some reason take effect for Qt GTK+ style so hmmmf do manually
        #at least for this window
        #how give everything the same color?
        #20221114 fonts erbij gezet
        #added some styles for qt4, because they dont render on qt5 systems
        styles="""
            * {{ 
            background-color:{background6}; color:{foreground6};
            font-family:"{font}"; font-size:{fontSize}px;}}
            QtGui.QWidget {{ background-color:{background6}; color:{foreground6};}}
            QObject {{ background-color:{background6}; color:{foreground6};}}
            QGridLayout {{ background-color:{background6}; color:{foreground6};}}
            QTabWidget {{ background-color:{background6}; color:{foreground6};}}
            QScrollBar {{ background-color:{background6}; color:{foreground6};}}
            QSlider {{ background-color:{background6}; color:{foreground6};}}
            QWidget {{ background-color:{background6}; color:{foreground6};}}
            QListWidget {{ background-color:{background4}; color:{foreground4};}}
            QListWidgetItem {{ background-color:{background4}; color:{foreground4};}}




            QTabBar::tab {{
                padding: 5px;
                margin: 1px;
                color:          {fg_gen};
                background-color:   {sel_gen};
                border-style:solid;
                border-width:1px;
                border-top-color:   {ts_gen};
                border-left-color:  {ts_gen};
                border-right-color: {bs_gen};
                border-bottom-color:    {bs_gen};
             }}

            QTabBar::tab::selected {{
                padding: 5px;
                margin: 1px;
                color:          {fg_gen};
                background-color:   {bg_gen};
                border-style:solid;
                border-width:1px;
                border-top-color:   {ts_gen};
                border-left-color:  {ts_gen};
                border-right-color: {bs_gen};
                border-bottom-color:    {bs_gen};
             }}



        """.format(**locals())
        self.setStyleSheet(styles)
        Globals.cdepanel.updateStyleSheet();


    def delayedApplyStyleSheet(self,delay=500):
        #oh damn this is just completely intractable HOW is this supposed to work
        #this all used to work so smoothly when i tried a similar thing 15 years ago ! :'('
        #QtCore.QTimer.singleShot(200,self.applyStyleSheet)
        self.xY5=QtCore.QTimer()
        self.xY5.setSingleShot(True)
        self.xY5.timeout.connect(self.applyStyleSheet)
        self.xY5.start(delay)

    def applyStyleSheet(self):
        def recursive_set(parent):
            for child in parent.findChildren(QtCore.QObject):
            #for child in parent.findChildren(QtGui.QWidget):
                try:
                    child.style().unpolish(self)
                    child.style().polish(self)
                    child.update()
                except: pass
                recursive_set(child)
        recursive_set(self)

def main():
    pass


if __name__ == '__main__':           
    main()                          
