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
"""Config-directory / config-file discovery for the CDE panel.

Extracted verbatim from cdepanel.py in Phase 4 (god-object decomposition).
Locates ~/.config/CdePanel (provisioning it on first run) and the panel
config file. Behaviour is unchanged from the original cdepanel.py functions
except a fixed NameError in findConfigFile1 (printed the wrong variable in
the not-found branch).
"""
import os
import sys
import shutil
import tempfile
import glob

import Globals
import GenDefaultDrawersAndLayout


#if target exists: copy contents of source to target
#if target not exist: copy

def cp_dir(source, target):
    if os.path.isdir(target):
        #copy the CONTENTS of source into the existing target dir
        #(was: cp -a {source}/* {target})
        for _item in os.listdir(source):
            _s=os.path.join(source,_item)
            _d=os.path.join(target,_item)
            if os.path.isdir(_s):
                shutil.copytree(_s,_d,symlinks=True,dirs_exist_ok=True)
            else:
                shutil.copy2(_s,_d)
    else:
        #this doesnt work if target already exist
        shutil.copytree(source,target,symlinks=True)


#install the bundled NsCDE icon theme (CDE-style freedesktop icon theme, GPL-3.0).
#run on every launch, not just first run: existing users (config dir already present)
#must still get the icon theme so apply_icons() in ThemeXfce can find it.
#idempotent - only copies when the destination is missing.
def installNsCDEIconTheme():
    nscde_icon_src=os.path.normpath(os.path.join(Globals.cdethemedirsrc, 'icon_themes/NsCDE'))
    nscde_icon_dst=os.path.normpath(os.path.join(os.path.expanduser("~"), '.local/share/icons/NsCDE'))
    if not os.path.isdir(nscde_icon_src) or os.path.isdir(nscde_icon_dst):
        return
    print('Installing NsCDE icon theme to '+nscde_icon_dst)
    #Copy into a temp dir next to the destination, then atomically rename it into
    #place. os.rename is atomic within one filesystem, so an interrupted copy only
    #ever leaves a partial temp dir - the real destination never appears
    #half-installed, and the next launch simply retries.
    dst_parent=os.path.dirname(nscde_icon_dst)
    tmpdir=None
    try:
        os.makedirs(dst_parent, exist_ok=True)
        #sweep any leftover temp dirs from a previously interrupted install
        for stale in glob.glob(os.path.join(dst_parent, '.NsCDE.tmp-*')):
            shutil.rmtree(stale, ignore_errors=True)
        tmpdir=tempfile.mkdtemp(prefix='.NsCDE.tmp-', dir=dst_parent)
        #copytree needs its target not to exist yet, so stage in a subdir
        staging=os.path.join(tmpdir, 'NsCDE')
        shutil.copytree(nscde_icon_src, staging, symlinks=True)
        os.rename(staging, nscde_icon_dst)
    except OSError as e:
        print("Failed to install NsCDE icon theme: "+str(e), file=sys.stderr)
    finally:
        if tmpdir is not None:
            shutil.rmtree(tmpdir, ignore_errors=True)


#configdir always in ~/.config/CdePanel
def findConfigDir():
    #install icon theme every launch (idempotent), independent of first-run config setup
    installNsCDEIconTheme()

    configdir=os.path.expanduser("~")+'/.config/CdePanel'
    if os.path.isdir(configdir):
        print('FOUND CONFIGDIR '+configdir)
        #regenerate the launcher layout on demand: if 'layout' is missing (e.g. the
        #user deleted it to pick up newly-installed or changed default apps), rebuild
        #it from the installed apps. Leaves the config file and other state untouched.
        layoutfile=os.path.join(configdir,'layout')
        if not os.path.isfile(layoutfile):
            print('No layout file in configdir; regenerating from installed apps')
            GenDefaultDrawersAndLayout.generate(configdir, 12)
        return configdir
    print('NO CONFIGDIR FOUND. Trying to create '+configdir)

    #SETTINGS FOR INITIAL RUN###############################################
    #SETTINGS FOR INITIAL RUN###############################################
    #SETTINGS FOR INITIAL RUN###############################################
    #INITIAL SETUP IS DONE HERE.. MOVE TO DIFFERENT FUNC
    
    #install cdepanel configdir
    #the src dir in the imei for pyinstaller--V
    configdirsrc=os.path.normpath(os.path.join(Globals.cdethemedirsrc,'scripts/CdePanel'))
    print('Trying to copy '+configdirsrc+' to '+configdir)
    try:
        #had some trouble with this, exited when there was a stale link
        #shutil.copytree(configdirsrc,configdir,symlinks=True)
        cp_dir(configdirsrc,configdir)
    except OSError as e: 
        print("Failed to create ~/config/CdePanel. Please install  manually...", e, file=sys.stderr)
        sys.exit()

    #install cdemotif*.desktop files
    applicationsdirsrc=os.path.normpath(os.path.join(Globals.cdethemedirsrc, 'scripts/CdePanel/applications'))
    applicationsdir=os.path.expanduser("~")+'/.local/share/applications'
    print('Trying to copy '+applicationsdirsrc+' to '+applicationsdir)
    try:
        #shutil.copytree(applicationsdirsrc,applicationsdir,symlinks=True)
        cp_dir(applicationsdirsrc,applicationsdir)
    except OSError as e: 
        print("Failed to install cdemotif applications. Please install manually...", e, file=sys.stderr)
        sys.exit()

    #install cdemotif*.png icons locally to fallback theme hicolor
    
    icondirsrc=os.path.normpath(os.path.join(Globals.cdethemedirsrc, 'scripts/CdePanel/xpm'))
    icondir=os.path.expanduser("~")+'/.local/share/icons/hicolor/48x48/apps'
    print('Trying to copy '+icondirsrc+' to '+icondir)
    try:
        #shutil.copytree(icondirsrc,icondir,symlinks=True)
        cp_dir(icondirsrc,icondir)
    except OSError as e: 
        print("Failed to install cdemotif icons. Please install manually...", e, file=sys.stderr)
        sys.exit()

    #default drawers with apps from system
    GenDefaultDrawersAndLayout.generate(configdir, 12)

    return configdir


#always use configfile 'config' in configdir
def findConfigFile1():
    tryconfigfile=os.path.normpath(os.path.join(Globals.configdir,'config'))
    if os.path.isfile(tryconfigfile):
        print('FOUND CONFIG FILE '+tryconfigfile)
        return tryconfigfile
    else: 
        print('CONFIG FILE NOT FOUND '+tryconfigfile)
        sys.exit()
