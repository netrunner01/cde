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
"""Panel process lifecycle (Phase 4 decomposition).

Extracted verbatim from cdepanel.py; these helpers never used `self`.
The actual app *spawning* lives in WorkspaceFuncs (Run/RunDesktopEntry);
callWindowStickyUntilExists stays on the panel widget (owns a QTimer).
"""
import os
import sys
import signal
import subprocess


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
