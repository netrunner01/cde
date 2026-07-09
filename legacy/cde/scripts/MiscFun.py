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
import os.path
import subprocess
import sys
import os


#calling xfconf-query (or other external commands) from inside pyinstaller environemnt
#can cause problems: remove LD_LIBRARY_PATH from env if present (this is inside pyinstaller env)
#then external command will use system libraries instead of ones in pyinstaller environment
#20221203 because pyinstaller sets this variable
pip_env = os.environ.copy()
if 'LD_LIBRARY_PATH' in pip_env:
    pip_env.pop('LD_LIBRARY_PATH')

# Phase 2 (shell-hardening): all three of these run an argv LIST with
# shell=False, so no metacharacter in an interpolated path can ever be
# interpreted by a shell. Callers must pass a list of tokens, e.g.
#   run_capture_oe(['find', pixmapdir, '-name', pattern])
# not a string. This closes the CWE-78 command-injection class
# (SEC-001/002/003/004/008). The pip_env (LD_LIBRARY_PATH stripped) is preserved
# because PyInstaller builds need external commands to use system libraries.


def _as_argv(cmd, caller):
    """Guard: reject the old string-command contract loudly. Every caller was
    migrated to pass a list; a stray string would silently break word-splitting."""
    if isinstance(cmd, (list, tuple)):
        return list(cmd)
    raise TypeError(
        f"{caller}() now requires an argv list, got str: {cmd!r}. "
        "Build a token list (shell=False) instead of a shell string."
    )


# NON BLOCKING — returns (stdout, stderr); never raises on nonzero exit.
# A missing executable is reported as ('', <error>) rather than raising, so
# callers that probe for optional commands (cmdExists, convertVersion, the
# ColorFun icon search) keep the tolerance the old shell=True form gave them
# (a missing command under a shell just returned 127 + a stderr message).
# (was execWSysLibsNonBlckStdOE)
def run_capture_oe(cmd):
    argv = _as_argv(cmd, "run_capture_oe")
    try:
        out = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env=pip_env, universal_newlines=True,
        )
    except OSError as e:
        return ('', str(e))
    (stdout, stderr) = out.communicate()
    return (stdout, stderr)


# NON BLOCKING — returns the Popen object (fire-and-forget style callers).
# (was execWSysLibNonBlock)
def run_bg(cmd):
    argv = _as_argv(cmd, "run_bg")
    try:
        p = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env=pip_env, universal_newlines=True,
        )
    except OSError as e:
        print(argv)
        print('!!!!!!!!!!!!!!!!!!!subprocess ERROR!!!!!!!!!!!!!!!!!!!!!!!')
        print(e)
        p = ''
    return p


# BLOCKING — returns stdout; raises CalledProcessError on nonzero (like check_output).
# (was execWSysLibsStdO)
def run_capture(cmd):
    argv = _as_argv(cmd, "run_capture")
    print(argv)
    output = subprocess.check_output(
        argv, stderr=subprocess.STDOUT, env=pip_env, universal_newlines=True,
    )
    print(output)
    return output


def cmd_exists(cmd, path=None):
    """ test if path contains an executable file with name"
    """
    if path is None:
        path = os.environ["PATH"].split(os.pathsep)

    for prefix in path:
        filename = os.path.normpath(os.path.join(prefix, cmd))
        executable = os.access(filename, os.X_OK)
        is_not_directory = os.path.isfile(filename)
        if executable and is_not_directory:
            return True
    return False


def checkFile(filename):
    if os.path.isfile(filename):
        return filename
    else:
        print('FILE NOT FOUND: '+filename)
        sys.exit()

def checkDir(filename):
    if os.path.isdir(filename):
        return filename
    else:
        print('DIRECTORY NOT FOUND: '+filename)
        sys.exit()

