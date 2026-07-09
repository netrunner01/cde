#!/usr/bin/env python3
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
"""Imaging helpers for the CDE panel (Phase 4 god-object decomposition).

Pure, instance-independent helpers extracted verbatim from cdepanel.py:
  * colorMap(panelColor): the resourcex sprite-sheet -> motif-colour map.
  * replaceColorsInPixmap(pixmap, fromcolor, tocolor): recolour a QPixmap.

NOTE: replaceColorsInPixmap is byte-identical to the copy still living in
ThemeGtk.py; collapsing that duplicate onto this canonical one is deferred
to Phase 5 (its sprite path has no test coverage yet).
"""
from PyQt5 import QtGui, QtCore


def colorMap(panelColor):
    panelColor=str(panelColor)
    return [                #identify -verbose resourcex.png:               #./motifcolors 8 Broica.dp:
        #['#000100',''],             #0: (  0,  1,  0) #000100 srgb(0,1,0)         #bg_color_1 #ed00a8007000
        #['#1600FF',''],             #1: ( 22,  0,255) #1600FF srgb(22,0,255)      #fg_color_1 #ffffffffffff
        #['#20211F',''],             #2: ( 32, 33, 31) #20211F srgb(32,33,31)      #sel_color_1 #c9738ecc5f33
        #['#FF0000',''],             #3: (255,  0,  0) #FF0000 red                 #ts_color_1 #f7cbda02c1d5
        #['#204955',''],             #4: ( 32, 73, 85) #204955 srgb(32,73,85)      #bs_color_1 #7f2e5a273c1a
        ['#414240','bs_color_2'],   #5: ( 65, 66, 64) #414240 srgb(65,66,64)       #bg_color_2 #9900991b99fe
        #['#5C4549',''],             #6: ( 92, 69, 73) #5C4549 srgb(92,69,73)      #fg_color_2 #ffffffffffff
        #['#FD05FF',''],             #7: (253,  5,255) #FD05FF srgb(253,5,255)     #sel_color_2 #820c822382e4
        ['#464D54','bs_color_3'],   #8: ( 70, 77, 84) #464D54 srgb(70,77,84)       #ts_color_2 #d2aad2b6d31a
        ['#4D4F4C','bs_color_2'],   #9: ( 77, 79, 76) #4D4F4C srgb(77,79,76)       #bs_color_2 #4f864f94500a
        ['#7C5939','bs_color_1'],  #10: (124, 89, 57) #7C5939 srgb(124,89,57)      #bg_color_3 #89559808aa00
        #['#68615B','bs_color_5'],  #11: (104, 97, 91) #68615B srgb(104,97,91)      #fg_color_3 #ffffffffffff
        ['#68615B','bs_color_'+panelColor],  #11: (104, 97, 91) #68615B srgb(104,97,91)      #fg_color_3 #ffffffffffff
        #['#626461',''],            #12: ( 98,100, 97) #626461 srgb(98,100,97)     #sel_color_3 #74bb813a9080
        ['#3B7C8C','sel_color_6'], #13: ( 59,124,140) #3B7C8C srgb(59,124,140)     #ts_color_3 #cbb8d232da1c
        #['#727471',''],            #14: (114,116,113) #727471 srgb(114,116,113)   #bs_color_3 #47444ee55838
        ['#818380','sel_color_2'], #15: (129,131,128) #818380 srgb(129,131,128)    #bg_color_4 #68006f008200
        #['#4B92A7',''],            #16: ( 75,146,167) #4B92A7 srgb(75,146,167)    #fg_color_4 #ffffffffffff
        #['#B8878C',''],            #17: (184,135,140) #B8878C srgb(184,135,140)   #sel_color_4 #58665e596e80
        #['#929491',''],            #18: (146,148,145) #929491 srgb(146,148,145)   #ts_color_4 #bac4bdf4c69b
        ['#8998AB','bg_color_3'],  #19: (137,152,171) #8998AB srgb(137,152,171)    #bs_color_4 #32dc36493f93
        ['#979996','bg_color_2'],  #20: (151,153,150) #979996 srgb(151,153,150)    #bg_color_5 #c600b2d2a87e
        #['#A9988D','sel_color_5'], #21: (169,152,141) #A9988D srgb(169,152,141)    #fg_color_5 #000000000000
        ['#A9988D','sel_color_'+panelColor], #21: (169,152,141) #A9988D srgb(169,152,141)    #fg_color_5 #000000000000
        #['#ABADAA',''],            #22: (171,173,170) #ABADAA srgb(171,173,170)   #sel_color_5 #a84c97ff8f37
        ['#EDA86E','bg_color_1'],  #23: (237,168,110) #EDA86E srgb(237,168,110)    #ts_color_5 #e720dee6da78
        #['#C5B3A8','bg_color_5'],  #24: (197,179,168) #C5B3A8 srgb(197,179,168)    #bs_color_5 #6b6160fb5b61
        ['#C5B3A8','bg_color_'+panelColor],  #24: (197,179,168) #C5B3A8 srgb(197,179,168)    #bs_color_5 #6b6160fb5b61
        #['#0CFF00',''],            #25: ( 12,255,  0) #0CFF00 srgb(12,255,0)      #bg_color_6 #49009200a700
        #['#BBBDBA',''],            #26: (187,189,186) #BBBDBA srgb(187,189,186)   #fg_color_6 #ffffffffffff
        ['#ABCFD8','ts_color_6'],  #27: (171,207,216) #ABCFD8 srgb(171,207,216)    #sel_color_6 #3e0c7c198df3
        #['#00FFFF',''],            #28: (  0,255,255) #00FFFF cyan                #ts_color_6 #ada7ce80d7f3
        #['#DEC9CC',''],            #29: (222,201,204) #DEC9CC srgb(222,201,204)   #bs_color_6 #248149035383
        ['#C9D1DA','ts_color_3'],  #30: (201,209,218) #C9D1DA srgb(201,209,218)    #bg_color_7 #b70087008d00
        ['#CDD2D5','ts_color_2'],  #31: (205,210,213) #CDD2D5 srgb(205,210,213)    #fg_color_7 #ffffffffffff
        ['#FAD9BE','ts_color_1'],  #32: (250,217,190) #FAD9BE srgb(250,217,190)    #sel_color_7 #9b8c72c077d9
        #['#DDDFDC',''],            #33: (221,223,220) #DDDFDC srgb(221,223,220)   #ts_color_7 #dfd6cab1cd56
        ['#E7DED7','ts_color_'+panelColor],            #34: (231,222,215) #E7DED7 srgb(231,222,215)   #bs_color_7 #5ef8460f492c
        #['#FFFF01',''],            #35: (255,255,  1) #FFFF01 srgb(255,255,1)     #bg_color_8 #938eab73bf00
        #['#FEFFFC',''],            #36: (254,255,252) #FEFFFC srgb(254,255,252)   #fg_color_8 #ffffffffffff
        #['#C5B3A8','']             #37: (197,179,168) #C5B3A8 srgb(197,179,168)   #sel_color_8 #7d6b91bba259
    ]                                                                              #ts_color_8 #d0f0db4ee3ca
                                                                                   #bs_color_8 #4e845b3b65a2


def replaceColorsInPixmap(pixmap,fromcolor,tocolor):
        mask = pixmap.createMaskFromColor(QtGui.QColor(fromcolor), QtCore.Qt.MaskOutColor)
        p = QtGui.QPainter(pixmap)
        p.setPen(QtGui.QColor(tocolor))
        p.drawPixmap(pixmap.rect(), mask, mask.rect())
        p.end()
