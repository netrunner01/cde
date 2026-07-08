#!/usr/bin/env python3
# -*- coding: utf-8 -*-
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


def restartPanel():
    #deze werkt niet..
    #execWSysLibNonBlock(sys.argv[0])
    subprocess.Popen([sys.argv[0]], universal_newlines=True)
    os.kill(os.getpid(), signal.SIGINT)
    sys.exit(0)
    return


def exitProgram(): 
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
