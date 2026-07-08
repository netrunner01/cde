#!/usr/bin/env python3
# -*- coding: utf-8 -*-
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


#configdir always in ~/.config/CdePanel
def findConfigDir():
    configdir=os.path.expanduser("~")+'/.config/CdePanel'
    if os.path.isdir(configdir):
        print('FOUND CONFIGDIR '+configdir)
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

    #install NsCDE icon theme (CDE-style freedesktop icon theme, GPL-3.0)
    nscde_icon_src=os.path.normpath(os.path.join(Globals.cdethemedirsrc, 'icon_themes/NsCDE'))
    nscde_icon_dst=os.path.normpath(os.path.join(os.path.expanduser("~"), '.local/share/icons/NsCDE'))
    if os.path.isdir(nscde_icon_src) and not os.path.isdir(nscde_icon_dst):
        print('Installing NsCDE icon theme to '+nscde_icon_dst)
        try:
            shutil.copytree(nscde_icon_src, nscde_icon_dst, symlinks=True)
        except OSError as e:
            print("Failed to install NsCDE icon theme: "+str(e), file=sys.stderr)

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
