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
#import signal
#signal.signal(signal.SIGINT, signal.SIG_DFL)
import re
import os
import sys
import shutil
import subprocess
from PyQt5 import QtCore, QtGui, QtWidgets
import MotifColors
import Globals
from MotifColors import colorize_bg
from MiscFun import *

import time

#XFCE image-style values for xfconf-query
XFCE_STYLE_NONE=0
XFCE_STYLE_CENTERED=1
XFCE_STYLE_TILED=2
XFCE_STYLE_STRETCHED=3
XFCE_STYLE_SCALED=4
XFCE_STYLE_ZOOMED=5

screenHeight=600
def prepareBackDrops(opts):
    global screenHeight
    screenHeight=QtWidgets.QApplication.primaryScreen().geometry().height()
    #Each workspace's backdrop is an independent ImageMagick 'convert' writing a
    #distinct BACKDROP{i}.png, so launch them concurrently instead of one-blocking-
    #the-next: serial spawns here were the main color-change freeze. colorize_bg
    #stays serial (fast, and it uses shared MotifColors module state), only the
    #convert subprocesses run in parallel; we wait for them all below.
    procs=[]
    for i in range(1,opts.nworkspaces+1):
        wscol=opts.workspacecolors[i]
        backdropsrc=opts.workspacebackdrops[i]
        if backdropsrc=="Gradient":scaletoheight=True
        else:scaletoheight=False
        p=prepareBackdrop(opts,i,backdropsrc,wscol,scaletoheight)
        if p:procs.append(p)
    #wait for every convert to finish (and drain its pipes) before callers read
    #the BACKDROP*.png files
    for p in procs:
        try:p.communicate()
        except Exception as e:print('backdrop convert wait failed: '+str(e))
#all backdrops are called backdrop.pm, converted to backdrop.png
#def prepareBackdrop(self,i,backdropsrc,wscol,scaletoheight):
def prepareBackdrop(opts,i,backdropsrc,wscol,scaletoheight):
    print(Globals.backdropdir)
    global screenHeight
    scaleopts=[]
    if scaletoheight:scaleopts=['-geometry','x{}'.format(screenHeight)]
    #colorize backdrop to given motif colorset. produces xpm
    palettefile=os.path.normpath(os.path.join(Globals.palettedir,opts.currentpalettefile))
    backdropin=os.path.normpath(os.path.join(Globals.backdropdir,"""{backdropsrc}.pm""".format(**locals())))
    backdropoutxpm=os.path.normpath(os.path.join(Globals.backdropdir,"""BACKDROP{i}.xpm""".format(**locals())))
    #todo checkfile shouldnt exit the program
    colorize_bg(checkFile(backdropin),backdropoutxpm,checkFile(palettefile),opts.ncolors,wscol)
    #convert original colored cde pm file to fit screen if required
    backdropoutpng=os.path.normpath(os.path.join(Globals.backdropdir,"""BACKDROP{i}.png""".format(**locals())))
    #Launch convert non-blocking and hand the Popen back to prepareBackDrops,
    #which waits for all of them together (was a blocking run_capture per
    #workspace -> serial ImageMagick spawns).
    #'-limit thread 1': convert self-parallelizes across every core by default, so
    #6 running at once just thrash each other; pinning each to one thread lets the
    #6 concurrent jobs fill the cores properly (~6x faster than serial here).
    #Byte-identical output vs the unpinned convert.
    if Globals.convertversion>0:
        return run_bg(['convert', '-limit', 'thread', '1', *scaleopts, backdropoutxpm, backdropoutpng])
    return None

#IN LAPTOP XUBUNTU IT IS THIS
#/backdrop/screen0/monitor0/workspace0/last-image
#/backdrop/screen0/monitor0/workspace1/last-image
#BUT IN VIRTUALBOX INSTALL OF XUBUNTU IT WAS
#/backdrop/screen0/monitorVGA-1/workspace0/last-image
#/backdrop/screen0/monitorVGA-1/workspace1/last-image
#THERE WERE ALSO OTHER MONITOR AND SCREEN ENTRIES IN SETTINGS EDITOR
#DONT KNOW WHAT THOSE ARE FOR ONLY THE ONES WITH 'WORKSPACEN' SEEM TO
#AFFECT THE ACTUAL BACKGROUND. DUNNO.
#20221030
#didnt work in virtualbox, so modified to set the backrop file in all
#'monitor' entries for xfce4-desktop property. 
def xfconfWorkspacePaths():
    """Get all workspace paths from xfconf-query with error handling and fallbacks."""
    wspaths = []
    try:
        # Query workspace paths via argv (no shell). Was:
        #   xfconf-query --list 2>/dev/null | grep workspace | grep last-image
        def _list_ws_lastimage():
            try:
                r = subprocess.run(['xfconf-query', '-c', 'xfce4-desktop', '--list'],
                                   capture_output=True, text=True, timeout=10)
            except Exception:
                return []
            return [l for l in r.stdout.splitlines()
                    if 'workspace' in l and 'last-image' in l]

        cmdout = _list_ws_lastimage()

        if not cmdout:
            # If no workspaces found, try to create default workspace entries
            print("No XFCE workspace paths found, creating defaults...")
            _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', '/backdrop/single-workspace-mode', '-t', 'bool', '-s', 'false', '--create'])
            _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', '/backdrop/screen0/monitor0/workspace0/last-image', '-t', 'string', '-s', '', '--create'])
            cmdout = _list_ws_lastimage()
        
        # Extract workspace paths
        for line in cmdout:
            line = line.strip()
            if not line:
                continue
            match = re.search(r'(^.*workspace\d+)', line)
            if match:
                wspaths.append(match.group(1).strip())
        
        if wspaths:
            # Deduplicate while preserving order
            seen = set()
            unique = []
            for p in wspaths:
                if p not in seen:
                    seen.add(p)
                    unique.append(p)
            wspaths = unique
            print(f"Found {len(wspaths)} workspace path(s): {wspaths}")
        else:
            print("No workspace paths found after query, using default")
            wspaths = ["/backdrop/screen0/monitor0/workspace"]
            
    except Exception as e:
        print(f"Error getting XFCE workspace paths: {e}")
        wspaths = ["/backdrop/screen0/monitor0/workspace"]  # Fallback value
        
    return wspaths

def imageStyleForBackdrop(backdropsrc):
    """Return the XFCE image-style value for the given backdrop type."""
    if backdropsrc=="Gradient":
        return XFCE_STYLE_STRETCHED
    else:
        return XFCE_STYLE_TILED

def initXfceBackdops(opts):
    """Initialize XFCE backdrops with error handling and fallbacks."""
    print("Initializing XFCE backdrops...")
    
    try:
        # Set single-workspace-mode to false if not already set
        _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', '/backdrop/single-workspace-mode', '-t', 'bool', '-s', 'false', '--create'])
        _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', '/backdrop/single-workspace-mode', '-s', 'false'])
        
        # Set xfce backdrops to BACKDROPN.png
        for i in range(1, opts.nworkspaces + 1):
            try:
                backdropsrc=opts.workspacebackdrops[i]
                style=imageStyleForBackdrop(backdropsrc)
                setXfBackdrop(i,style)
            except Exception as e:
                print(f"Warning: Could not set backdrop for workspace {i}: {e}")
                continue
                
    except Exception as e:
        print(f"Error initializing XFCE backdrops: {e}")
        print("Continuing without backdrop initialization...")

def _run_cmd_logged(argv):
    """Run an argv LIST (shell=False) with a timeout and log stdout/stderr.
    Phase 2: was shell=True on a command string; now takes a token list so no
    metacharacter can reach a shell. A missing executable returns False (the
    `2>/dev/null || true` the old strings carried is now just: stderr captured,
    failures reported as False)."""
    try:
        result = subprocess.run(argv, capture_output=True, text=True,
                                timeout=10, env=os.environ.copy())
        if result.stdout.strip():
            print(f"  stdout: {result.stdout.strip()}")
        if result.stderr.strip():
            print(f"  stderr: {result.stderr.strip()}")
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"  TIMEOUT: {' '.join(argv)[:80]}")
        return False
    except Exception as e:
        print(f"  ERROR: {e}")
        return False

def _try_feh_backdrop(bgfile, image_style):
    """Fallback: set backdrop using feh if available."""
    try:
        subprocess.run(['which', 'feh'], capture_output=True, check=True)
    except Exception:
        print("Backdrop fallback: feh not found")
        return False
    if image_style == XFCE_STYLE_TILED:
        feh_mode = '--bg-tile'
    elif image_style in (XFCE_STYLE_STRETCHED, XFCE_STYLE_ZOOMED):
        feh_mode = '--bg-fill'
    elif image_style == XFCE_STYLE_SCALED:
        feh_mode = '--bg-max'
    elif image_style == XFCE_STYLE_CENTERED:
        feh_mode = '--bg-center'
    else:
        feh_mode = '--bg-tile'
    argv = ['feh', feh_mode, bgfile]
    print(f"Backdrop fallback: trying feh: {' '.join(argv)}")
    return _run_cmd_logged(argv)

def _try_xsetroot_backdrop(bgfile):
    """Fallback: set backdrop using display (ImageMagick) on the X root window."""
    print(f"Backdrop fallback: trying display -window root")
    return _run_cmd_logged(['display', '-window', 'root', bgfile])

def setXfBackdrop(workspacenr,image_style=XFCE_STYLE_TILED):
    """Set backdrop for a specific workspace with error handling and fallbacks.
    image_style: XFCE image-style value (2=tiled, 3=stretched, etc.)
    
    Tries in order:
      1. xfconf-query (proper XFCE method)
      2. xfdesktop --reload (force XFCE to pick up changes)
      3. feh (direct X11 wallpaper setter)
      4. display -window root (ImageMagick fallback)
    """
    try:
        print(f"Setting backdrop for workspace {workspacenr} (image-style={image_style})")
        
        bgfile = os.path.normpath(os.path.join(Globals.backdropdir, f"BACKDROP{workspacenr}.png"))
        
        # Ensure the backdrop file exists
        if not os.path.exists(bgfile):
            print(f"Backdrop file not found: {bgfile}")
            return
        
        print(f"Backdrop file: {bgfile}")
        
        # Adjust workspace number (0-based for XFCE)
        workspace_idx = workspacenr - 1
        
        # --- Method 1: xfconf-query ---
        xfconf_success = False
        
        # Get workspace paths with fallback
        workspacepaths = xfconfWorkspacePaths()
        if not workspacepaths:
            print("No workspace paths found, using default")
            workspacepaths = ["/backdrop/screen0/monitor0/workspace"]
        
        print(f"Workspace paths: {workspacepaths}")
        
        for workspace_path in workspacepaths:
            try:
                # Remove any existing workspace number
                base_path = re.sub(r'workspace\d+$', '', workspace_path)
                # Add the target workspace number
                ws_path = f"{base_path}workspace{workspace_idx}"
                
                # Set the backdrop image (try --create first, then without)
                print(f"xfconf-query: setting {ws_path}/last-image")
                ok = _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', f'{ws_path}/last-image', '-t', 'string', '-s', bgfile, '--create'])
                if not ok:
                    ok = _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', f'{ws_path}/last-image', '-s', bgfile])
                if ok:
                    xfconf_success = True

                # Set the image style (tiled vs stretched etc.)
                print(f"xfconf-query: setting {ws_path}/image-style = {image_style}")
                ok2 = _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', f'{ws_path}/image-style', '-t', 'int', '-s', str(image_style), '--create'])
                if not ok2:
                    _run_cmd_logged(['xfconf-query', '-c', 'xfce4-desktop', '-p', f'{ws_path}/image-style', '-s', str(image_style)])
                
            except Exception as e:
                print(f"Warning: Could not set backdrop for {workspace_path}: {e}")
                continue
        
        # --- Method 2: Force xfdesktop to reload ---
        # Even if xfconf-query succeeds, xfdesktop may not pick up changes
        # immediately (especially in proot where D-Bus signaling can be unreliable)
        print("Triggering xfdesktop reload...")
        _run_cmd_logged(['xfdesktop', '--reload'])
        # Also try sending SIGUSR1 to xfdesktop (older XFCE versions)
        _run_cmd_logged(['pkill', '-USR1', 'xfdesktop'])
        
        if xfconf_success:
            print("Backdrop set via xfconf-query")
            return
        
        # --- Method 3: feh fallback ---
        print("xfconf-query failed, trying fallback methods...")
        if _try_feh_backdrop(bgfile, image_style):
            print("Backdrop set via feh")
            return
        
        # --- Method 4: ImageMagick display fallback ---
        if _try_xsetroot_backdrop(bgfile):
            print("Backdrop set via display -window root")
            return
        
        print("WARNING: All backdrop methods failed. Background was not changed.")
                
    except Exception as e:
        print(f"Error in setXfBackdrop: {e}")
        import traceback
        traceback.print_exc()











