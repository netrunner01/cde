#!/usr/bin/env python3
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
# NOTE: previously `from ColorFun import *` sat here, creating a Globals<->ColorFun
# import cycle. Globals references nothing from ColorFun, so it was removed (Phase 4).
# -*- coding: utf-8 -*-
#import os.path
#from Opts import Opts #kan niet hier omat in opts zelf globals wordt geimporteerd
#!!!!!!!!!!!!!!!!!!IN OTHER FILES THESE BECOME 'Globals.COLORS' ETC
#!!!!!!!!!!!!!!!!!!IN OTHER FILES THESE BECOME 'Globals.COLORS' ETC
#!!!!!!!!!!!!!!!!!!IN OTHER FILES THESE BECOME 'Globals.COLORS' ETC
#!!!!!!!!!!!!!!!!!!IN OTHER FILES THESE BECOME 'Globals.COLORS' ETC
#!!!!!!!!!!!!!!!!!!IN OTHER FILES THESE BECOME 'Globals.COLORS' ETC
#!!!!!!!!!!!!!!!!!!IN OTHER FILES THESE BECOME 'Globals.COLORS' ETC
#!!!!!!!!!!!!!!!!!!IN OTHER FILES THESE BECOME 'Globals.COLORS' ETC
NCOLORS=8
CURRENTPALETTE=3
PALETTEDIR='palettes'
#COLORS=readMotifColors(NCOLORS,PALETTEDIR+'/'+'BeigeRose.dp')
#keep global for now
PALETTES=['Broica.dp', 'Alpine.dp', 'Arizona.dp', 'BeigeRose.dp', 'Black.dp', 'BlackWhite.dp', 'BlueOrange.dp', 'BlueShades.dp', 'Broica.dp', 'BroicaMod.dp', 'BroicaWhite.dp', 'BrownShades.dp', 'Cabernet.dp', 'Camouflage.dp', 'Charcoal.dp', 'Chocolate.dp', 'Cinnamon.dp', 'Clay.dp', 'Crimson.dp', 'DarkBlue2.dp', 'DarkBlue.dp', 'DarkGold.dp', 'Default.dp', 'Delphinium.dp', 'Desert.dp', 'Golden.dp', 'Grass.dp', 'GrayScale.dp', 'GreenShades.dp', 'lilac2.dp', 'Lilac.dp', 'Mustard1.dp', 'Mustard.dp', 'Neptune.dp', 'NorthernSky.dp', 'Nutmeg.dp', 'Olive.dp', 'Orange.dp', 'Orchid.dp', 'Outcomes.dp', 'PBNJ.dp', 'Sand.dp', 'SantaFe.dp', 'Savannah.dp', 'SeaFoam.dp', 'SkyRed.dp', 'SoftBlue.dp', 'SouthWest.dp', 'Summer.dp', 'Test1.dp', 'Test2.dp', 'Test.dp', 'Testing.dp', 'Tundra.dp', 'Tust.dp', 'Urchin.dp', 'Wheat.dp', 'WhiteBlack.dp', 'White.dp', 'Windows.dp']
WIN=[]
EXECUTABLE=None

OPTS=[]

cdepanel=None



