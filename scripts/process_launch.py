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
"""Panel process lifecycle + app-browser lookup (Phase 4 decomposition).

Extracted verbatim from cdepanel.py; these three helpers never used `self`.
The actual app *spawning* lives in WorkspaceFuncs (Run/RunDesktopEntry);
callWindowStickyUntilExists stays on the panel widget (owns a QTimer).

NOTE: findAppBrowser preserves a pre-existing latent bug -- if none of its
candidate .desktop files exist, `desktopentrypath` is unbound (NameError).
Left as-is to keep this a behaviour-faithful move; harden separately.
"""
import os
import sys
import signal
import subprocess

import platform_utils


def _flushPendingSave():
    """Write a pending (delayed) panel save now: Restart and Quit end the process with
    SIGINT, which never runs it, and a restarted panel reads the layout at once."""
    try:
        import Globals
        p = getattr(Globals, 'cdepanel', None)
        t = getattr(p, 'saveAllTimer', None)
        if t is not None and t.isActive():
            t.stop()
            p.doSave()
    except Exception as e:
        print('saving before exit: ' + repr(e))


def restartPanel():
    _flushPendingSave()
    #deze werkt niet..
    #execWSysLibNonBlock(sys.argv[0])
    subprocess.Popen([sys.argv[0]], universal_newlines=True)
    os.kill(os.getpid(), signal.SIGINT)
    sys.exit(0)
    return


def exitProgram(): 
    _flushPendingSave()
    #just exit all thread man
    os.kill(os.getpid(), signal.SIGINT)
    sys.exit()


def findAppBrowser():
    _share = platform_utils.get_system_share()
    _localapps = os.path.expanduser('~/.local/share/applications')
    path=os.path.join(_share, 'applications')
    alternatives=[os.path.join(_localapps, 'cdemotif-install-icon.desktop'),
                os.path.join(_localapps, 'cdemotif-appfinder.desktop'),
                os.path.join(_share, 'applications', 'xfce4-appfinder.desktop'),
                os.path.join(_share, 'applications', 'Thunar.desktop'),
                os.path.join(_share, 'applications', 'org.kde.dolphin.desktop')]
    for a in alternatives:
        if os.path.isfile(a):
            desktopentrypath=a
            break
    return desktopentrypath
