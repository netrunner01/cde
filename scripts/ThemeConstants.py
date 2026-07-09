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
# PYTHON 3 COMPATIBILITY
"""
Theme Constants

This module defines constants used across all theme implementations.
"""

# Theme names
THEME_BASE_NAME = 'cdetheme'
THEME_XFCE = f"{THEME_BASE_NAME}-xfce"
THEME_LXQT = f"{THEME_BASE_NAME}-lxqt"
THEME_GTK = f"{THEME_BASE_NAME}-gtk"

# Color definitions - DO NOT MODIFY THESE VALUES
COLOR_ACTIVE_TITLE_BG = "#4e5d89"
COLOR_ACTIVE_TITLE_TEXT = "#ffffff"
COLOR_INACTIVE_TITLE_BG = "#a0a0a0"
COLOR_INACTIVE_TITLE_TEXT = "#000000"
COLOR_BORDER = "#4e5d89"
COLOR_MENU_BG = "#dcdcdc"
COLOR_MENU_TEXT = "#000000"
COLOR_MENU_ACTIVE_BG = "#4e5d89"
COLOR_MENU_ACTIVE_TEXT = "#ffffff"
COLOR_TOOLTIP_BG = "#4e5d89"
COLOR_TOOLTIP_TEXT = "#ffffff"

# Font settings
FONT_DEFAULT = "Sans 10"
FONT_BOLD = "Sans Bold 10"
FONT_WINDOW_TITLE = FONT_BOLD

# Window manager button layout
BUTTON_LAYOUT = "menu:minimize,maximize,close"

# Icon and cursor themes
ICON_THEME = "NsCDE"
CURSOR_THEME = "cde"
