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
import sys
import os
import shutil
from os.path import expanduser

from PyQt5 import QtCore, QtGui, QtWidgets

import Globals
from MiscFun import *
from MotifColors import colorize_bg
from DesktopEnvironment import detect_desktop_environment, get_environment_module

class Theme():
    def __init__(self, opts):
        """Initialize the theme system."
        
        Args:
            opts: Options object containing theme settings
        """
        self.opts = opts
        
        # Detect the current desktop environment
        self.environment = detect_desktop_environment().name.lower()
        print(f"Detected desktop environment: {self.environment}")
        
        # Load the appropriate theme module
        self.theme = get_environment_module(self.environment)
        self.theme.opts = self.opts
        
        # For backward compatibility
        self.curXfTheme = 'cdetheme'
        self.screenHeight = '1024'  # Default, will be updated
    def initTheme(self):
        """Initialize the theme system."""
        print("Initializing theme system...")
        
        # Initialize the theme for the detected environment
        if not hasattr(self, 'theme') or not self.theme:
            print("No theme module loaded, falling back to default")
            from ThemeXfce import XfceTheme
            self.theme = XfceTheme(self.opts)
        
        # Initialize the theme
        success = self.theme.init_theme()
        if not success:
            print("Failed to initialize theme", file=sys.stderr)
            return False
            
        print(f"Theme initialized for {self.environment}")
        return True

    
    def updateThemeNow(self):
        """Update the theme immediately."""
        print("Updating theme now...")
        return self._update_theme_components()
        
    def updateTheme(self, delay=300):
        """Update the theme after a short delay."
        
        Args:
            delay: Delay in milliseconds before applying the update
        """
        print(f"Scheduling theme update in {delay}ms...")
        
        # If we have a pending update, stop it
        if hasattr(self, 'updatextimer') and self.updatextimer.isActive():
            self.updatextimer.stop()
            
        # Schedule the update
        self.updatextimer = QtCore.QTimer()
        self.updatextimer.setSingleShot(True)
        self.updatextimer.timeout.connect(self._update_theme_components)
        self.updatextimer.start(delay)
        
    def _update_theme_components(self):
        """Update all theme components."""
        print("Updating theme components...")
        
        if not hasattr(self, 'theme') or not self.theme:
            print("No theme module loaded, initializing...")
            if not self.initTheme():
                print("Failed to initialize theme", file=sys.stderr)
                return
        
        try:
            # Update the theme using the appropriate module
            success = self.theme.update_theme()
            
            # Apply all theme components
            if success:
                # only touch what the settings enable: window decorations only with
                # themeWindecs, icons/cursor/fonts only with themeGtk
                opts = getattr(self.theme, 'opts', None)
                windecs = getattr(opts, 'themeWindecs', 'xfce')
                gtk = getattr(opts, 'themeGtk', True)
                self.theme.apply_colors()
                if windecs == 'xfce':
                    self.theme.apply_window_decorations()
                if gtk:
                    self.theme.apply_icons()
                    self.theme.apply_cursor_theme()
                    self.theme.apply_font_settings()
                
                print("Theme update completed successfully")
                return True
            else:
                print("Theme update failed", file=sys.stderr)
                return False
                
        except Exception as e:
            print(f"Error updating theme: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            return False



