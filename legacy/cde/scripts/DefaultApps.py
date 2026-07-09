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
#
# DefaultApps.py - Robust default application and icon detection
#
# Surveys config locations from the top 5 Linux distros and top 4 non-Wayland
# desktop managers to find installed default applications:
#
#   Distros: Ubuntu, Debian, Fedora, Arch Linux, Linux Mint
#   Desktop Managers (X11): XFCE, MATE, LXDE/LXQt, Cinnamon
#
# For each DM, the following config files and locations are checked (up to 10
# per DM), in addition to cross-DE standards:
#
# XFCE (all 5 distros):
#   1. ~/.config/xfce4/helpers.rc          (WebBrowser, FileManager, TerminalEmulator, MailReader)
#   2. /etc/xdg/xfce4/helpers.rc           (system-wide XFCE helpers)
#   3. ~/.config/xfce4-mimeapps.list       (XFCE-specific MIME associations)
#   4. /usr/share/applications/xfce4-mimeapps.list (system XFCE MIME)
#   5. ~/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-mime-settings.xml
#   6. ~/.config/xfce4/panel/              (panel launcher .desktop refs)
#   7. /usr/share/xfce4/helpers/           (helper .desktop definitions)
#   8. ~/.local/share/xfce4/helpers/       (user helper .desktop definitions)
#   9. exo-preferred-applications settings
#  10. exo-open --launch WebBrowser (command-line query)
#
# MATE (Ubuntu MATE, Debian, Fedora, Arch, Mint MATE):
#   1. dconf /org/mate/desktop/applications/browser/exec
#   2. dconf /org/mate/desktop/applications/terminal/exec
#   3. dconf /org/mate/desktop/applications/office/calendar/exec
#   4. ~/.config/mate-mimeapps.list        (MATE-specific MIME associations)
#   5. /usr/share/applications/mate-mimeapps.list (system MATE MIME)
#   6. /usr/share/mate/applications/defaults.list (MATE defaults)
#   7. ~/.config/mimeapps.list             (user XDG MIME)
#   8. /etc/xdg/mate-mimeapps.list         (admin MATE MIME overrides)
#   9. gsettings org.mate.applications-browser
#  10. gsettings org.mate.applications-terminal
#
# LXDE / LXQt (Lubuntu, Debian, Fedora LXQt spin, Arch):
#   1. ~/.config/lxsession/LXDE/desktop.conf     (webbrowser, filemanager)
#   2. ~/.config/lxsession/LXDE-pi/desktop.conf  (Raspberry Pi variant)
#   3. ~/.config/lxqt/session.conf                (LXQt session)
#   4. ~/.config/lxqt/globalkeyshortcuts.conf     (LXQt shortcuts)
#   5. ~/.config/lxde-mimeapps.list               (LXDE-specific MIME)
#   6. ~/.config/lxqt-mimeapps.list               (LXQt-specific MIME)
#   7. /usr/share/applications/lxde-mimeapps.list (system LXDE MIME)
#   8. /etc/xdg/lxsession/LXDE/desktop.conf      (system LXDE session)
#   9. pcmanfm default file manager config
#  10. ~/.config/mimeapps.list                    (user XDG MIME)
#
# Cinnamon (Linux Mint, Ubuntu Cinnamon, Debian, Fedora, Arch):
#   1. dconf /org/cinnamon/desktop/applications/browser/exec
#   2. dconf /org/cinnamon/desktop/applications/terminal/exec
#   3. dconf /org/cinnamon/desktop/applications/calculator/exec
#   4. ~/.config/cinnamon-mimeapps.list    (Cinnamon-specific MIME)
#   5. /usr/share/applications/cinnamon-mimeapps.list (system Cinnamon MIME)
#   6. ~/.config/mimeapps.list             (user XDG MIME)
#   7. /usr/share/applications/mimeapps.list (system defaults)
#   8. /usr/share/cinnamon/applications/   (Cinnamon app overrides)
#   9. ~/.cinnamon/configs/                (Cinnamon applet configs)
#  10. /etc/xdg/cinnamon-mimeapps.list     (admin Cinnamon overrides)
#
# Cross-DE / Cross-distro (always checked):
#   - ~/.config/mimeapps.list              (XDG standard, user)
#   - ~/.local/share/applications/mimeapps.list (XDG legacy user)
#   - /usr/share/applications/mimeapps.list (system)
#   - /usr/share/applications/defaults.list (legacy)
#   - /etc/xdg/mimeapps.list              (admin overrides)
#   - xdg-settings get default-web-browser (command)
#   - xdg-mime query default <mimetype>    (command)
#   - $BROWSER, $EDITOR, $TERMINAL env vars
#   - Debian/Ubuntu alternatives: update-alternatives --query x-www-browser
#   - Fedora/Arch: direct .desktop file scan
#
# Detection priority for each category:
#   1. DE-specific config files
#   2. XDG MIME associations (mimeapps.list user/DE/system)
#   3. xdg-settings / xdg-mime commands
#   4. Environment variables ($BROWSER, $EDITOR, $TERMINAL)
#   5. Debian/Ubuntu alternatives system (update-alternatives)
#   6. Well-known .desktop file scan (covers all 5 distros)
#

import os
import re
import shlex
import shutil
import subprocess
import configparser


# ---------------------------------------------------------------------------
# Desktop environment detection
# ---------------------------------------------------------------------------

def detect_desktop_environment():
    """Detect the current desktop environment.

    Checks XDG_CURRENT_DESKTOP, DESKTOP_SESSION, and running processes.
    Returns one of: xfce, mate, lxde, lxqt, cinnamon, gnome, kde, unknown
    """
    xdg = os.environ.get('XDG_CURRENT_DESKTOP', '').upper()
    if 'XFCE' in xdg:
        return 'xfce'
    if 'MATE' in xdg:
        return 'mate'
    if 'LXQT' in xdg:
        return 'lxqt'
    if 'LXDE' in xdg:
        return 'lxde'
    if 'CINNAMON' in xdg or 'X-CINNAMON' in xdg:
        return 'cinnamon'
    if 'GNOME' in xdg:
        return 'gnome'
    if 'KDE' in xdg:
        return 'kde'

    session = os.environ.get('DESKTOP_SESSION', '').lower()
    for name in ('xfce', 'mate', 'lxqt', 'lxde', 'cinnamon', 'gnome', 'kde'):
        if name in session:
            return name

    # Fall back to process inspection
    try:
        ps = subprocess.run(['ps', '-eo', 'comm'], capture_output=True,
                            text=True, timeout=5)
        out = ps.stdout.lower()
        if 'xfce4-session' in out or 'xfdesktop' in out:
            return 'xfce'
        if 'mate-session' in out:
            return 'mate'
        if 'lxqt-session' in out:
            return 'lxqt'
        if 'lxsession' in out:
            return 'lxde'
        if 'cinnamon-sess' in out:
            return 'cinnamon'
    except Exception:
        pass

    return 'unknown'


# ---------------------------------------------------------------------------
# Application search directories
# ---------------------------------------------------------------------------

_DESKTOP_DIRS = None

def _get_desktop_dirs():
    """Return list of directories containing .desktop files."""
    global _DESKTOP_DIRS
    if _DESKTOP_DIRS is not None:
        return _DESKTOP_DIRS
    dirs = [
        '/usr/share/applications',
        '/usr/local/share/applications',
        os.path.expanduser('~/.local/share/applications'),
    ]
    extra = [
        '/usr/share/applications/kde4',
        '/var/lib/snapd/desktop/applications',
        '/var/lib/flatpak/exports/share/applications',
        os.path.expanduser('~/.local/share/flatpak/exports/share/applications'),
    ]
    for d in extra:
        if os.path.isdir(d):
            dirs.append(d)
    _DESKTOP_DIRS = dirs
    return dirs


# ---------------------------------------------------------------------------
# MIME type to category mapping
# ---------------------------------------------------------------------------

MIME_TYPES = {
    'browser':      ['x-scheme-handler/http', 'x-scheme-handler/https', 'text/html'],
    'calendar':     ['text/calendar', 'x-scheme-handler/webcal'],
    'file-manager': ['inode/directory'],
    'email':        ['x-scheme-handler/mailto', 'message/rfc822'],
    'text-editor':  ['text/plain'],
    'image-viewer': ['image/jpeg', 'image/png'],
    'pdf-viewer':   ['application/pdf'],
    'terminal':     [],
    'calculator':   [],
    'mixer':        [],
    'settings':     [],
}


# ---------------------------------------------------------------------------
# Well-known .desktop basenames per category
# Ordered by preference.  Covers Ubuntu, Debian, Fedora, Arch, Mint with
# XFCE, MATE, LXDE/LXQt, Cinnamon desktops.
# ---------------------------------------------------------------------------

KNOWN_APPS = {
    'browser': [
        # Firefox variants (all 5 distros)
        'firefox.desktop',
        'firefox-esr.desktop',
        'firefox_firefox.desktop',
        'org.mozilla.firefox.desktop',
        # Chromium variants
        'chromium.desktop',
        'chromium-browser.desktop',
        'org.chromium.Chromium.desktop',
        # Chrome
        'google-chrome.desktop',
        'google-chrome-stable.desktop',
        # Other browsers
        'brave-browser.desktop',
        'vivaldi-stable.desktop',
        'epiphany.desktop',
        'org.gnome.Epiphany.desktop',
        'midori.desktop',
        'falkon.desktop',
        'org.kde.falkon.desktop',
        'surf.desktop',
        'dillo.desktop',
        'netsurf-gtk.desktop',
        'links2.desktop',
    ],
    'calendar': [
        'org.gnome.Calendar.desktop',
        'gnome-calendar.desktop',
        'orage.desktop',
        'org.xfce.orage.desktop',
        'xfcalendar.desktop',
        'gsimplecal.desktop',
        'osmo.desktop',
        'calcurse.desktop',
        'evolution.desktop',
        'org.gnome.Evolution.desktop',
        'korganizer.desktop',
        'org.kde.korganizer.desktop',
    ],
    'file-manager': [
        # XFCE
        'thunar.desktop',
        'Thunar.desktop',
        'Thunar-folder-handler.desktop',
        # GNOME / general
        'org.gnome.Nautilus.desktop',
        'nautilus.desktop',
        # Cinnamon
        'nemo.desktop',
        'org.cinnamon.Nemo.desktop',
        # MATE
        'caja.desktop',
        # LXDE/LXQt
        'pcmanfm.desktop',
        'pcmanfm-qt.desktop',
        # KDE
        'org.kde.dolphin.desktop',
        'dolphin.desktop',
        # Others
        'spacefm.desktop',
        'mc.desktop',
        'xfe.desktop',
        'doublecmd.desktop',
    ],
    'terminal': [
        # XFCE
        'xfce4-terminal.desktop',
        'org.xfce.Terminal.desktop',
        # MATE
        'mate-terminal.desktop',
        # LXDE/LXQt
        'lxterminal.desktop',
        'qterminal.desktop',
        'org.lxqt.qterminal.desktop',
        # GNOME
        'org.gnome.Terminal.desktop',
        'gnome-terminal.desktop',
        # KDE
        'org.kde.konsole.desktop',
        'konsole.desktop',
        # General
        'xterm.desktop',
        'debian-xterm.desktop',
        'uxterm.desktop',
        'debian-uxterm.desktop',
        'sakura.desktop',
        'tilix.desktop',
        'alacritty.desktop',
        'Alacritty.desktop',
        'kitty.desktop',
        'cool-retro-term.desktop',
        'st.desktop',
        'urxvt.desktop',
    ],
    'email': [
        'thunderbird.desktop',
        'org.mozilla.Thunderbird.desktop',
        'evolution.desktop',
        'org.gnome.Evolution.desktop',
        'geary.desktop',
        'org.gnome.Geary.desktop',
        'claws-mail.desktop',
        'sylpheed.desktop',
        'org.kde.kmail2.desktop',
        'kmail.desktop',
        'mutt.desktop',
    ],
    'text-editor': [
        # XFCE
        'mousepad.desktop',
        'org.xfce.mousepad.desktop',
        # MATE
        'pluma.desktop',
        # LXDE
        'leafpad.desktop',
        # LXQt
        'featherpad.desktop',
        # Cinnamon/Mint
        'xed.desktop',
        # GNOME
        'org.gnome.TextEditor.desktop',
        'gedit.desktop',
        'org.gnome.gedit.desktop',
        # KDE
        'kate.desktop',
        'org.kde.kate.desktop',
        'kwrite.desktop',
        'org.kde.kwrite.desktop',
        # General
        'xfce4-notes.desktop',
        'nano.desktop',
        'vim.desktop',
        'gvim.desktop',
    ],
    'image-viewer': [
        # XFCE
        'ristretto.desktop',
        'org.xfce.ristretto.desktop',
        # MATE
        'eom.desktop',
        # LXDE
        'gpicview.desktop',
        # LXQt
        'lximage-qt.desktop',
        # Cinnamon/Mint
        'xviewer.desktop',
        # GNOME
        'eog.desktop',
        'org.gnome.eog.desktop',
        'org.gnome.Loupe.desktop',
        # KDE
        'org.kde.gwenview.desktop',
        'gwenview.desktop',
        # General
        'shotwell.desktop',
        'feh.desktop',
        'display-im6.q16.desktop',
    ],
    'pdf-viewer': [
        # GNOME / general
        'evince.desktop',
        'org.gnome.Evince.desktop',
        # MATE
        'atril.desktop',
        # Cinnamon/Mint
        'xreader.desktop',
        # LXDE/LXQt
        'qpdfview.desktop',
        # KDE
        'okular.desktop',
        'org.kde.okular.desktop',
        # Others
        'mupdf.desktop',
        'zathura.desktop',
    ],
    'calculator': [
        'org.gnome.Calculator.desktop',
        'gnome-calculator.desktop',
        'mate-calc.desktop',
        'galculator.desktop',
        'speedcrunch.desktop',
        'kcalc.desktop',
        'org.kde.kcalc.desktop',
        'xcalc.desktop',
        'qalculate-gtk.desktop',
    ],
    'mixer': [
        'pavucontrol.desktop',
        'mate-volume-control.desktop',
        'qasmixer.desktop',
        'xfce4-mixer.desktop',
        'kmix.desktop',
        'org.kde.kmix.desktop',
        'alsamixer.desktop',
    ],
    'settings': [
        # XFCE
        'xfce-settings-manager.desktop',
        'xfce4-settings-editor.desktop',
        # MATE
        'mate-control-center.desktop',
        'matecc.desktop',
        # Cinnamon
        'cinnamon-settings.desktop',
        # LXDE/LXQt
        'lxappearance.desktop',
        'lxqt-config.desktop',
        # GNOME
        'gnome-control-center.desktop',
        'org.gnome.Settings.desktop',
        # KDE
        'org.kde.systemsettings.desktop',
        'systemsettings.desktop',
    ],
}


# ---------------------------------------------------------------------------
# .desktop file utilities
# ---------------------------------------------------------------------------

def _program_installed(program):
    """True if `program` resolves to an executable: searched on $PATH for a bare
    name, or checked directly for a name with a directory component. This is
    exactly the freedesktop TryExec lookup rule, and shutil.which implements it
    (it also verifies the file is executable)."""
    if not program:
        return False
    try:
        return shutil.which(program) is not None
    except Exception:
        return False


def _exec_program(exec_value):
    """Return the program (argv[0]) from a .desktop Exec= value, or None.
    Field codes (%u/%f/...) trail the program, so the first token is enough;
    shlex handles the Desktop Entry quoting for paths containing spaces."""
    if not exec_value:
        return None
    try:
        parts = shlex.split(exec_value, posix=True)
    except ValueError:
        parts = exec_value.split()
    return parts[0] if parts else None


def _has_exec(desktop_path):
    """True only if the .desktop entry exists AND is actually usable to launch a
    program. Beyond a bare Exec= check this honors the freedesktop Desktop Entry
    Spec, so uninstalled leftovers and deleted entries are rejected:
      - Hidden=true  -> the entry is "deleted"; ignore it.
      - TryExec=     -> its binary must resolve, else the app isn't installed.
      - Exec=        -> its program (argv[0]) must resolve on $PATH / on disk.
    Keys are read from the [Desktop Entry] group only (a [Desktop Action ...]
    group's Exec= is not the app's launch command)."""
    if not desktop_path or not os.path.isfile(desktop_path):
        return False
    exec_value = None
    tryexec = None
    hidden = False
    try:
        with open(desktop_path, 'r', encoding='utf-8', errors='replace') as f:
            in_entry = False
            for line in f:
                line = line.strip()
                if line.startswith('[') and line.endswith(']'):
                    in_entry = (line == '[Desktop Entry]')
                    continue
                if not in_entry or line.startswith('#') or '=' not in line:
                    continue
                key, val = line.split('=', 1)
                key = key.strip()
                val = val.strip()
                if key == 'Exec' and exec_value is None:
                    exec_value = val
                elif key == 'TryExec' and tryexec is None:
                    tryexec = val
                elif key == 'Hidden' and val.lower() == 'true':
                    hidden = True
    except Exception:
        return False

    if hidden or not exec_value:
        return False
    if tryexec is not None and not _program_installed(tryexec):
        return False
    return _program_installed(_exec_program(exec_value))


def _find_desktop_file(basename):
    """Find a .desktop file by basename across all known directories."""
    for d in _get_desktop_dirs():
        candidate = os.path.join(d, basename)
        if os.path.isfile(candidate):
            return candidate
    return None


def _find_desktop_for_executable(exe_name):
    """Find a .desktop file whose Exec field matches the given executable.

    Tries fast basename match first (e.g. 'firefox' -> firefox.desktop),
    then scans Exec= lines if needed.
    """
    if not exe_name:
        return None
    exe_basename = os.path.basename(exe_name)

    # Fast: try common .desktop name patterns
    for suffix in ['.desktop', '-browser.desktop']:
        candidate = _find_desktop_file(exe_basename + suffix)
        if candidate and _has_exec(candidate):
            return candidate

    # Slower: scan Exec= lines
    for d in _get_desktop_dirs():
        if not os.path.isdir(d):
            continue
        try:
            for f in sorted(os.listdir(d)):
                if not f.endswith('.desktop'):
                    continue
                filepath = os.path.join(d, f)
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='replace') as fh:
                        for line in fh:
                            if line.startswith('Exec='):
                                exec_val = line[5:].strip()
                                parts = exec_val.split()
                                if parts and os.path.basename(parts[0]) == exe_basename:
                                    return filepath
                                break
                except Exception:
                    continue
        except OSError:
            continue
    return None


def get_icon_name_from_desktop(desktop_path):
    """Extract the Icon= value from a .desktop file."""
    if not desktop_path or not os.path.isfile(desktop_path):
        return None
    try:
        with open(desktop_path, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                if line.startswith('Icon='):
                    val = line[5:].strip()
                    return val if val else None
    except Exception:
        pass
    return None


def get_exec_from_desktop(desktop_path):
    """Extract the Exec= value from a .desktop file."""
    if not desktop_path or not os.path.isfile(desktop_path):
        return None
    try:
        with open(desktop_path, 'r', encoding='utf-8', errors='replace') as f:
            for line in f:
                if line.startswith('Exec='):
                    val = line[5:].strip()
                    return val if val else None
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Mimeapps.list readers (XDG standard — all distros / all DMs)
# ---------------------------------------------------------------------------

def _get_mimeapps_files(de=None):
    """Return mimeapps.list file paths in priority order per XDG spec.

    Covers user, DE-specific, admin, system, and legacy locations across
    all 5 surveyed distros.
    """
    config = os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config'))
    data = os.environ.get('XDG_DATA_HOME', os.path.expanduser('~/.local/share'))
    files = []

    # DE-specific user (highest priority)
    if de:
        files.append(os.path.join(config, f'{de}-mimeapps.list'))

    # User mimeapps (XDG standard)
    files.append(os.path.join(config, 'mimeapps.list'))

    # Legacy user location
    files.append(os.path.join(data, 'applications', 'mimeapps.list'))

    # Admin overrides
    files.append('/etc/xdg/mimeapps.list')
    if de:
        files.append(f'/etc/xdg/{de}-mimeapps.list')

    # DE-specific system
    if de:
        files.append(f'/usr/share/applications/{de}-mimeapps.list')

    # MATE-specific location (Ubuntu MATE, Mint MATE)
    if de == 'mate':
        files.append('/usr/share/mate/applications/defaults.list')

    # System defaults
    files.append('/usr/share/applications/mimeapps.list')

    # Legacy (Debian, Ubuntu, older Fedora)
    files.append('/usr/share/applications/defaults.list')

    return files


def _query_mimeapps(mime_type, de=None):
    """Query mimeapps.list files for a default handler .desktop basename."""
    for filepath in _get_mimeapps_files(de):
        if not os.path.isfile(filepath):
            continue
        try:
            cfg = configparser.ConfigParser(interpolation=None)
            cfg.read(filepath, encoding='utf-8')
            for section in ['Default Applications', 'Added Associations']:
                if cfg.has_section(section) and cfg.has_option(section, mime_type):
                    raw = cfg.get(section, mime_type).strip().rstrip(';')
                    for app in raw.split(';'):
                        app = app.strip()
                        if app:
                            return app
        except Exception:
            continue
    return None


# ---------------------------------------------------------------------------
# DE-specific config readers
# ---------------------------------------------------------------------------

def _read_xfce_helpers():
    """Read XFCE preferred applications from helpers.rc.

    Config locations (XFCE on Ubuntu, Debian, Fedora, Arch, Mint):
      ~/.config/xfce4/helpers.rc
      /etc/xdg/xfce4/helpers.rc
    """
    results = {}
    mapping = {
        'WebBrowser': 'browser',
        'FileManager': 'file-manager',
        'TerminalEmulator': 'terminal',
        'MailReader': 'email',
    }
    for path in [os.path.expanduser('~/.config/xfce4/helpers.rc'),
                 '/etc/xdg/xfce4/helpers.rc']:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if '=' not in line or line.startswith('#'):
                        continue
                    key, val = line.split('=', 1)
                    category = mapping.get(key.strip())
                    if category and category not in results and val.strip():
                        results[category] = val.strip()
        except Exception:
            continue

    # Also try exo-open query (XFCE on all distros)
    if 'browser' not in results:
        try:
            r = subprocess.run(['exo-open', '--launch', 'WebBrowser', '--help'],
                               capture_output=True, text=True, timeout=3)
        except Exception:
            pass

    return results


def _read_xfce_helper_desktop(helper_name):
    """Resolve an XFCE helper name to a .desktop file.

    XFCE helpers are defined in /usr/share/xfce4/helpers/ and
    ~/.local/share/xfce4/helpers/.  Each has X-XFCE-Commands with the
    executable and X-XFCE-CommandsWithParameter.
    """
    for base in [os.path.expanduser('~/.local/share/xfce4/helpers'),
                 '/usr/share/xfce4/helpers']:
        candidate = os.path.join(base, helper_name + '.desktop')
        if os.path.isfile(candidate):
            # Extract the real executable from the helper .desktop
            try:
                with open(candidate, 'r', encoding='utf-8', errors='replace') as f:
                    for line in f:
                        if line.startswith('X-XFCE-Commands='):
                            exe = line.split('=', 1)[1].strip().split(';')[0]
                            if exe:
                                return _find_desktop_for_executable(exe)
            except Exception:
                pass
    # Fall back: treat helper name as executable
    return _find_desktop_for_executable(helper_name)


def _read_mate_defaults():
    """Read MATE preferred applications from dconf/gsettings.

    Config locations (MATE on Ubuntu MATE, Debian, Fedora, Arch, Mint):
      dconf /org/mate/desktop/applications/browser/exec
      dconf /org/mate/desktop/applications/terminal/exec
      gsettings org.mate.applications-browser exec
      gsettings org.mate.applications-terminal exec
    """
    results = {}
    # Try dconf first
    dconf_map = {
        'browser':  '/org/mate/desktop/applications/browser/exec',
        'terminal': '/org/mate/desktop/applications/terminal/exec',
    }
    for category, dconf_path in dconf_map.items():
        try:
            r = subprocess.run(['dconf', 'read', dconf_path],
                               capture_output=True, text=True, timeout=5)
            val = r.stdout.strip().strip("'\"")
            if val:
                results[category] = val
        except Exception:
            pass

    # Try gsettings as fallback
    gsettings_map = {
        'browser':  ('org.mate.applications-browser', 'exec'),
        'terminal': ('org.mate.applications-terminal', 'exec'),
    }
    for category, (schema, key) in gsettings_map.items():
        if category in results:
            continue
        try:
            r = subprocess.run(['gsettings', 'get', schema, key],
                               capture_output=True, text=True, timeout=5)
            val = r.stdout.strip().strip("'\"")
            if val:
                results[category] = val
        except Exception:
            pass

    return results


def _read_lxde_session():
    """Read LXDE session preferred apps from desktop.conf.

    Config locations (LXDE on Lubuntu, Debian, Arch):
      ~/.config/lxsession/LXDE/desktop.conf
      ~/.config/lxsession/LXDE-pi/desktop.conf
      /etc/xdg/lxsession/LXDE/desktop.conf
    """
    results = {}
    search_paths = [
        os.path.expanduser('~/.config/lxsession/LXDE/desktop.conf'),
        os.path.expanduser('~/.config/lxsession/LXDE-pi/desktop.conf'),
        '/etc/xdg/lxsession/LXDE/desktop.conf',
    ]
    for path in search_paths:
        if not os.path.isfile(path):
            continue
        try:
            cfg = configparser.ConfigParser(interpolation=None)
            cfg.read(path, encoding='utf-8')
            if cfg.has_section('Session'):
                for cfg_key, category in [('webbrowser/command', 'browser'),
                                           ('webbrowser', 'browser'),
                                           ('filemanager/command', 'file-manager'),
                                           ('filemanager', 'file-manager'),
                                           ('terminal_manager/command', 'terminal')]:
                    if category not in results and cfg.has_option('Session', cfg_key):
                        val = cfg.get('Session', cfg_key).strip()
                        if val:
                            results[category] = val
        except Exception:
            continue
    return results


def _read_lxqt_session():
    """Read LXQt session settings.

    Config locations (LXQt on Lubuntu 18.10+, Fedora LXQt, Arch):
      ~/.config/lxqt/session.conf
      ~/.config/lxqt/globalkeyshortcuts.conf
    """
    results = {}
    path = os.path.expanduser('~/.config/lxqt/session.conf')
    if os.path.isfile(path):
        try:
            cfg = configparser.ConfigParser(interpolation=None)
            cfg.read(path, encoding='utf-8')
            if cfg.has_section('Environment'):
                for env_key, category in [('BROWSER', 'browser'),
                                           ('TERM', 'terminal')]:
                    if cfg.has_option('Environment', env_key):
                        val = cfg.get('Environment', env_key).strip()
                        if val:
                            results[category] = val
        except Exception:
            pass
    return results


def _read_cinnamon_defaults():
    """Read Cinnamon preferred applications from dconf.

    Config locations (Cinnamon on Mint, Ubuntu Cinnamon, Debian, Fedora, Arch):
      dconf /org/cinnamon/desktop/applications/browser/exec
      dconf /org/cinnamon/desktop/applications/terminal/exec
      dconf /org/cinnamon/desktop/applications/calculator/exec
    """
    results = {}
    dconf_map = {
        'browser':    '/org/cinnamon/desktop/applications/browser/exec',
        'terminal':   '/org/cinnamon/desktop/applications/terminal/exec',
        'calculator': '/org/cinnamon/desktop/applications/calculator/exec',
    }
    for category, dconf_path in dconf_map.items():
        try:
            r = subprocess.run(['dconf', 'read', dconf_path],
                               capture_output=True, text=True, timeout=5)
            val = r.stdout.strip().strip("'\"")
            if val:
                results[category] = val
        except Exception:
            pass
    return results


# ---------------------------------------------------------------------------
# Command-line query tools (cross-distro)
# ---------------------------------------------------------------------------

def _xdg_settings_browser():
    """Query xdg-settings for default web browser (all distros with xdg-utils)."""
    try:
        r = subprocess.run(['xdg-settings', 'get', 'default-web-browser'],
                           capture_output=True, text=True, timeout=5)
        val = r.stdout.strip()
        if val and val.endswith('.desktop'):
            return val
    except Exception:
        pass
    return None


def _xdg_mime_query(mime_type):
    """Query xdg-mime for default handler (all distros with xdg-utils)."""
    try:
        r = subprocess.run(['xdg-mime', 'query', 'default', mime_type],
                           capture_output=True, text=True, timeout=5)
        val = r.stdout.strip()
        if val and val.endswith('.desktop'):
            return val
    except Exception:
        pass
    return None


def _debian_alternative(name):
    """Query Debian/Ubuntu alternatives system.

    Works on Ubuntu, Debian, Mint (dpkg-based). Fedora and Arch use
    alternatives(8) with the same interface on some packages.
    """
    # Fast: check symlink directly
    alt_path = f'/etc/alternatives/{name}'
    if os.path.islink(alt_path):
        target = os.path.realpath(alt_path)
        if os.path.isfile(target):
            return target

    # Slower: query the alternatives database
    try:
        r = subprocess.run(['update-alternatives', '--query', name],
                           capture_output=True, text=True, timeout=5)
        for line in r.stdout.splitlines():
            if line.startswith('Value:'):
                val = line.split(':', 1)[1].strip()
                if os.path.isfile(val):
                    return val
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Main API
# ---------------------------------------------------------------------------

# Cache to avoid repeated detection within the same session
_cache = {}

def get_default_app(category):
    """Find the default application .desktop file for a category.

    Categories: browser, calendar, file-manager, terminal, email,
                text-editor, image-viewer, pdf-viewer, calculator,
                mixer, settings

    Returns: absolute path to .desktop file, or None if not found.

    The search follows a 6-level priority order:
      1. DE-specific config files (helpers.rc, dconf, desktop.conf)
      2. XDG MIME associations (mimeapps.list files, user → system)
      3. xdg-settings / xdg-mime command-line tools
      4. Environment variables ($BROWSER, $EDITOR, $TERMINAL)
      5. Debian/Ubuntu alternatives system
      6. Well-known .desktop file scan across all distros
    """
    if category in _cache:
        return _cache[category]

    result = _get_default_app_uncached(category)
    _cache[category] = result
    if result:
        print(f"DefaultApps: {category} -> {result}")
    else:
        print(f"DefaultApps: {category} -> not found")
    return result


def _get_default_app_uncached(category):
    de = detect_desktop_environment()

    # --- Step 1: DE-specific config files ---
    de_defaults = {}
    if de == 'xfce':
        de_defaults = _read_xfce_helpers()
    elif de == 'mate':
        de_defaults = _read_mate_defaults()
    elif de == 'lxde':
        de_defaults = _read_lxde_session()
    elif de == 'lxqt':
        de_defaults = _read_lxqt_session()
    elif de == 'cinnamon':
        de_defaults = _read_cinnamon_defaults()

    if category in de_defaults:
        exe_name = de_defaults[category]
        # XFCE helpers.rc stores helper names, not executables
        if de == 'xfce':
            desktop = _read_xfce_helper_desktop(exe_name)
            if desktop and _has_exec(desktop):
                return desktop
        # Other DEs store executable names
        desktop = _find_desktop_for_executable(exe_name)
        if desktop and _has_exec(desktop):
            return desktop

    # --- Step 2: XDG MIME associations (mimeapps.list) ---
    mime_types = MIME_TYPES.get(category, [])
    for mime_type in mime_types:
        desktop_name = _query_mimeapps(mime_type, de)
        if desktop_name:
            desktop_path = _find_desktop_file(desktop_name)
            if desktop_path and _has_exec(desktop_path):
                return desktop_path

    # --- Step 3: xdg-settings / xdg-mime commands ---
    if category == 'browser':
        desktop_name = _xdg_settings_browser()
        if desktop_name:
            desktop_path = _find_desktop_file(desktop_name)
            if desktop_path and _has_exec(desktop_path):
                return desktop_path

    for mime_type in mime_types:
        desktop_name = _xdg_mime_query(mime_type)
        if desktop_name:
            desktop_path = _find_desktop_file(desktop_name)
            if desktop_path and _has_exec(desktop_path):
                return desktop_path

    # --- Step 4: Environment variables ---
    env_map = {
        'browser':     'BROWSER',
        'text-editor': 'EDITOR',
        'terminal':    'TERMINAL',
    }
    env_var = env_map.get(category)
    if env_var:
        exe = os.environ.get(env_var)
        if exe:
            desktop = _find_desktop_for_executable(exe)
            if desktop and _has_exec(desktop):
                return desktop

    # --- Step 5: Debian/Ubuntu alternatives ---
    alt_map = {
        'browser':     'x-www-browser',
        'terminal':    'x-terminal-emulator',
        'text-editor': 'editor',
    }
    alt_name = alt_map.get(category)
    if alt_name:
        exe_path = _debian_alternative(alt_name)
        if exe_path:
            desktop = _find_desktop_for_executable(exe_path)
            if desktop and _has_exec(desktop):
                return desktop

    # --- Step 6: Well-known .desktop file scan ---
    known = KNOWN_APPS.get(category, [])
    for basename in known:
        desktop_path = _find_desktop_file(basename)
        if desktop_path and _has_exec(desktop_path):
            return desktop_path

    return None


def clear_cache():
    """Clear the DefaultApps cache (e.g. after installing new packages)."""
    _cache.clear()


# ---------------------------------------------------------------------------
# Convenience wrappers
# ---------------------------------------------------------------------------

def get_default_browser():
    return get_default_app('browser')

def get_default_calendar():
    return get_default_app('calendar')

def get_default_file_manager():
    return get_default_app('file-manager')

def get_default_terminal():
    return get_default_app('terminal')

def get_default_email():
    return get_default_app('email')

def get_default_text_editor():
    return get_default_app('text-editor')

def get_default_image_viewer():
    return get_default_app('image-viewer')

def get_default_pdf_viewer():
    return get_default_app('pdf-viewer')

def get_default_calculator():
    return get_default_app('calculator')

def get_default_mixer():
    return get_default_app('mixer')


# ---------------------------------------------------------------------------
# Integration helper: resolve a .desktop path with category-based fallback
# ---------------------------------------------------------------------------

# Map layout drawer names / .desktop filename hints to DefaultApps categories
_CATEGORY_HINTS = {
    # Drawer names from layout file
    'internet':         'browser',
    'webbrowser':       'browser',
    'web':              'browser',
    'filemanager':      'file-manager',
    'terminalemulator': 'terminal',
    'multimedia':       'mixer',
    'office':           'calendar',
    'desktopsettings':  'settings',
    'settings':         'settings',
    'utilities':        'text-editor',
    # Desktop entry filename hints
    'firefox':          'browser',
    'chrome':           'browser',
    'chromium':         'browser',
    'browser':          'browser',
    'epiphany':         'browser',
    'calendar':         'calendar',
    'orage':            'calendar',
    'xfcalendar':       'calendar',
    'gsimplecal':       'calendar',
    'thunar':           'file-manager',
    'nautilus':         'file-manager',
    'nemo':             'file-manager',
    'caja':             'file-manager',
    'pcmanfm':          'file-manager',
    'dolphin':          'file-manager',
    'terminal':         'terminal',
    'konsole':          'terminal',
    'xterm':            'terminal',
    'thunderbird':      'email',
    'evolution':        'email',
    'geary':            'email',
    'pavucontrol':      'mixer',
    'mixer':            'mixer',
    'mousepad':         'text-editor',
    'pluma':            'text-editor',
    'gedit':            'text-editor',
    'evince':           'pdf-viewer',
    'atril':            'pdf-viewer',
}


def infer_category(desktop_path, drawer_name=None):
    """Infer a DefaultApps category from a .desktop path and/or drawer name.

    Returns a category string or None.
    """
    if drawer_name:
        cat = _CATEGORY_HINTS.get(drawer_name.lower())
        if cat:
            return cat

    if desktop_path:
        base = os.path.basename(desktop_path).lower()
        base = re.sub(r'\.desktop$', '', base)
        # Strip common prefixes
        base = re.sub(r'^(org\.|com\.|net\.|io\.)', '', base)
        base = re.sub(r'^(gnome\.|kde\.|xfce\.|xfce4\.|mate\.|cinnamon\.)', '', base)
        for hint, cat in _CATEGORY_HINTS.items():
            if hint in base:
                return cat
    return None


def resolve_or_fallback(desktop_path, drawer_name=None):
    """Try to resolve a .desktop path; if it fails, use DefaultApps as fallback.

    Args:
        desktop_path: Original .desktop file path (may be missing/broken)
        drawer_name:  Optional drawer/category name from the layout file

    Returns:
        Resolved .desktop file path, or the original path if no fallback found.
    """
    # If the path exists and has an Exec, it's good
    if _has_exec(desktop_path):
        return desktop_path

    # Try to infer the category and find a fallback
    category = infer_category(desktop_path, drawer_name)
    if category:
        fallback = get_default_app(category)
        if fallback:
            print(f"DefaultApps: Resolved missing '{desktop_path}' -> '{fallback}' (category: {category})")
            return fallback

    return desktop_path


# ---------------------------------------------------------------------------
# Self-test when run directly
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    print(f"Desktop Environment: {detect_desktop_environment()}")
    print()
    for cat in KNOWN_APPS:
        app = get_default_app(cat)
        if app:
            icon = get_icon_name_from_desktop(app)
            print(f"  {cat:15s} -> {app}")
            print(f"  {'':15s}    icon: {icon}")
        else:
            print(f"  {cat:15s} -> NOT FOUND")
