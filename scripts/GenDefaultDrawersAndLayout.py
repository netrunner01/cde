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
#ADAPTED FROM 'OBAMENU' VERSION 1.1.7  ! 

#see here and here1

#additional categories

#Building
#Debugger
#IDE
#GUIDesigner
#Profiling
#RevisionControl
#Translation
#Calendar
#ContactManagement
#Database
#Dictionary
#Chart
#Email
#Finance
#FlowChart
#PDA
#ProjectManagement
#Presentation
#Spreadsheet
#WordProcessor
#2DGraphics
#VectorGraphics
#RasterGraphics
#3DGraphics
#Scanning
#OCR
#Photography
#Publishing
#Viewer
#TextTools
#DesktopSettings
#HardwareSettings
#Printing
#PackageManager
#Dialup
#InstantMessaging
#Chat
#IRCClient
#FileTransfer
#HamRadio
#News
#P2P
#RemoteAccess
#Telephony
#TelephonyTools
#VideoConference
#WebBrowser
#WebDevelopment
#Midi
#Mixer
#Sequencer
#Tuner
#TV
#AudioVideoEditing
#Player
#Recorder
#DiscBurning
#ActionGame
#AdventureGame
#ArcadeGame
#BoardGame
#BlocksGame
#CardGame
#KidsGame
#LogicGame
#RolePlaying
#Simulation
#SportsGame
#StrategyGame
#Art
#Construction
#Music
#Languages
#Science
#ArtificialIntelligence
#Astronomy
#Biology
#Chemistry
#ComputerScience
#DataVisualization
#Economy
#Electricity
#Geography
#Geology
#Geoscience
#History
#ImageProcessing
#Literature
#Math
#NumericalAnalysis
#MedicalSoftware
#Physics
#Robotics
#Sports
#ParallelComputing
#Amusement
#Archiving
#Compression
#Electronics
#Emulator
#Engineering
#FileTools
#FileManager
#TerminalEmulator
#Filesystem
#Monitor
#Security
#Accessibility
#Calculator
#Clock
#TextEditor
#Documentation
#Core
#KDE
#GNOME
#GTK
#Qt
#Motif
#Java
#ConsoleOnly

#reserved categories
#Screensaver
#TrayIcon
#Applet
#Shell
################################################################################


import os
import re
import sys
import Globals
import platform_utils
import DefaultApps

#https://standards.freedesktop.org/menu-spec/latest/apas02.html
applications_dirs = platform_utils.get_applications_dirs()
image_dir_base = platform_utils.get_system_share() # without "pixmaps" -/usr/local/share in FreeBSD, /usr/share on linux, $PREFIX/share on Termux
icon_Theme = "Humanity"
image_cat_prefix = "applications-"  # if empty will create no icon text only menu
application_groups = (
"Office",
"Science",
"Development",
"Graphics",
"Internet",
"Games",
"System",
"Multimedia",
"Utilities",
"DesktopSettings",
"Mixer",
"FileManager",
"Documentation",
"Settings",
"TerminalEmulator",
"Monitor"
)

group_aliases = {"Audio":"Multimedia","AudioVideo":"Multimedia","Network":"Internet","Game":"Games", "Utility":"Utilities", "GTK":"",  "GNOME":""}
ignoreList = ("evince-previewer", "Ted",  "wingide3.2", "python3.4", "feh","xfce4-power-manager-settings" )
terminal_string = "evte -e"         # your favourites terminal exec string
simpleOBheader = False  # print(full xml style OB header)
# --- End of user config ---
 
import glob
import os.path

class dtItem(object):
    def __init__(self, fName):
        self.fileName = fName
        self.Name = ""
        self.Comment = ""
        self.Exec = ""
        self.Terminal = None
        self.Type = ""
        self.Icon = ""
        self.Categories = ()

    def addName(self, data):
        self.Name = xescape(data)

    def addComment(self, data):
        self.Comment = data

    def addExec(self, data):
        if len(data) > 3 and data[-2] == '%':   # get rid of filemanager arguments in dt files
            data = data[:-2].strip()
        self.Exec = data

    def addIcon(self, data):
        self.Icon = ""
        if image_cat_prefix == "":
            return
        image_dir = image_dir_base + "/pixmaps/"
        di = data.strip()
        if len(di) < 3:
            #"Error in {}: Invalid or no icon '{}'" % (self.fileName,  di)
            return
        dix = di.find("/")      # is it a full path?
        if dix >= 0 and dix <= 2:    # yes, its a path (./path or ../path or /path ...)
            self.Icon = di
            return
        #else a short name like "myapp"
        tmp = image_dir + di + ".*"
        tmp = glob.glob(tmp)
        if len(tmp) > 0:
            self.Icon = tmp[0]
        return

    def addTerminal(self, data):
        if data == "True" or data == "true":
            self.Terminal = True
        else:
            self.Terminal = False

    def addType(self, data):
        self.Type = data

    def addCategories(self, data):
        self.Categories = data

def getCatIcon(cat):
    iconDir = image_dir_base + "/icons/" + icon_Theme + "/categories/24/"
    cat = image_cat_prefix + cat.lower()
    tmp = glob.glob(iconDir + cat + ".*")
    if len(tmp) > 0:
        return tmp[0]
    return ""

def xescape(s):
    Rep = {"&":"&amp;", "<":"&lt;", ">":"&gt;",  "'":"&apos;", '"':'&quot;'}
    for p in ("&", "<", ">",  "'",'"'):
        sl = len(s); last = -1
        while last < sl:
            i = s.find(p,  last+1)
            if i < 0:
                done = True
                break
            last = i
            l = s[:i]
            r = s[i+1:]
            s = l + Rep[p] + r
    return s

def process_category(cat, curCats,  appGroups = application_groups,  aliases = group_aliases ):
    # first process aliases
    if cat in aliases:
        if aliases[cat] == "":
            return ""                               # ignore this one
        cat = aliases[cat]
    if cat in appGroups and cat not in curCats:  # valid categories only and no doublettes, please
        curCats.append(cat)
        return cat
    return ""


def process_dtfile(dtf,  catDict):  # process this file & extract relevant info
    active = False          # parse only after "[Desktop Entry]" line
    fh = open(dtf, 'r', encoding='utf-8')
    lines = fh.readlines()
    this = dtItem(dtf)
    for l in lines:
        l = l.strip()
        if l == "[Desktop Entry]":
            active = True
            continue
        if active == False:     # we don't care about licenses or other comments'
            continue
        if l == None or len(l) < 1 or l[0] == '#':
            continue
        if l[0]== '[' and l !=  "[Desktop Entry]":
            active = False
            continue
        # else
        eqi = l.split('=')
        if len(eqi) < 2:
            print("Error: Invalid .desktop line'" + l + "'")
            continue
        # Check what it is ...
        if eqi[0] == "Name":
            this.addName(eqi[1])
        elif eqi[0] == "Comment":
            this.addComment(eqi[1])
        elif eqi[0] == "Exec":
            this.addExec(eqi[1])
        elif eqi[0] == "Icon":
            this.addIcon(eqi[1])
        elif eqi[0] == "Terminal":
            this.addTerminal(eqi[1])
        elif eqi[0] == "Type":
            if eqi[1] != "Application":
                continue
            this.addType(eqi[1])
        elif eqi[0] == "Categories":
            if eqi[1]=="":
                eqi[1]="Utility"
            if eqi[1][-1] == ';':
                eqi[1] = eqi[1][0:-1]
            cats = []
            # DEBUG 
            dtCats = eqi[1].split(';')
            for cat in dtCats:
                result = process_category(cat,  cats)
            this.addCategories(cats)
        else:
            continue
    # add to catDict
    #this.dprint()
    if len(this.Categories) > 0:        # don't care about stuff w/o category'
        for cat in this.Categories:
            catDict[cat].append(this)

categoryDict = {}

if __name__ == "__main__":


    print('hi')

##########################################################################################################
##########################################################################################################
##########################################################################################################
##########################################################################################################
#hier here adapted for cdepanel / cdetheme 

#in cdepanel.py
#GenDefaultDrawersAndLayout.generate(configdir,12)
# --------------------------------------------------------------------------- #
# Best-effort calendar-app detection (clock/date front-panel buttons).
#
# Goal: find ANY valid, compatible calendar app WITHOUT depending on DE env vars
# / xdg-mime (which desktop environments often populate poorly) and WITHOUT ever
# resolving to an office suite that merely handles text/calendar (.ics). Works
# across XFCE / MATE / LXQt / TDE. Best-effort: if nothing clearly qualifies,
# return 'NOAPP' rather than guess.
#
#   Primary signal : the .desktop self-declares `Categories=...;Calendar;` (the
#                    freedesktop category — accepts calendars we never listed).
#   Fallback       : a small, deliberately non-exhaustive calendar-name list,
#                    for apps that omit the category (e.g. some gsimplecal builds).
# --------------------------------------------------------------------------- #

# calendar name stems: reverse-DNS aware, word-boundaried so `\borage\b` matches
# org.xfce.orage but NOT storage. Kept intentionally small — best effort.
_CAL_NAME_RE = re.compile('|'.join([
    r'\borage\b', r'\bxfcalendar\b',                     # XFCE
    r'\bcalendar\b', r'\bgnome[-_]?calendar\b',          # GNOME/GTK (MATE/XFCE/LXQt)
    r'\bcalifornia\b', r'\bgsimplecal\b', r'\bosmo\b',   # GTK
    r'\bkorganizer\b', r'\bkalendar\b', r'\bmerkuro\b',  # KDE/TDE/LXQt (Qt)
    r'\bminetime\b', r'\bplanify\b',
]), re.IGNORECASE)

# companion launchers that share a calendar's name stem but aren't the app itself
_CAL_NOT_THE_APP_RE = re.compile(
    r'\b(settings|preferences|prefs|config|configuration|setup|wizard|'
    r'import|export|reminder|tray|applet|indicator)\b', re.IGNORECASE)

# suites/editors that grab text/calendar (.ics) but are NOT calendar UIs. The
# old code had only libreoffice/soffice, so OpenOffice etc. slipped through.
_CAL_BLOCKLIST = (
    'libreoffice', 'soffice', 'openoffice', 'ooo-', 'staroffice',
    'onlyoffice', 'wps-office', 'wps_office', 'freeoffice', 'softmaker',
    'thunderbird', 'evolution-data-server', 'kontact',
    'wine', 'notepad', 'gedit', 'kate', 'kwrite', 'mousepad', 'pluma', 'xed',
    'emacs', 'vim', 'nano', 'leafpad',
)

# deterministic best-effort preference when several calendars are present
_CAL_PREFERENCE = ('orage', 'xfcalendar', 'gnome-calendar', 'calendar', 'california',
                   'korganizer', 'merkuro', 'kalendar', 'gsimplecal', 'osmo')


def _cal_search_dirs(localappdir):
    return [localappdir, '/usr/share/applications', '/usr/local/share/applications',
            '/opt/trinity/share/applications',                # TDE (KDE 3.5 fork)
            '/var/lib/snapd/desktop/applications',
            '/var/lib/flatpak/exports/share/applications']


def _cal_desktop_id(basename):
    return re.sub(r'\.desktop$', '', basename, flags=re.IGNORECASE)


def _cal_name_variants(basename):
    # full id plus, for a reverse-DNS id, its trailing component:
    # org.xfce.orage -> {'org.xfce.orage','orage'}
    stem = _cal_desktop_id(basename)
    out = {stem}
    if '.' in stem:
        out.add(stem.rsplit('.', 1)[-1])
    return out


def _cal_is_blocked(basename):
    low = basename.lower()
    return any(b in low for b in _CAL_BLOCKLIST)


def _cal_name_match(basename):
    if _cal_is_blocked(basename) or _CAL_NOT_THE_APP_RE.search(_cal_desktop_id(basename)):
        return False
    return any(_CAL_NAME_RE.search(v) for v in _cal_name_variants(basename))


def _cal_category_match(path):
    # True if the .desktop declares the freedesktop `Calendar` category
    if _cal_is_blocked(os.path.basename(path)):
        return False
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                if line.startswith('Categories='):
                    cats = [c.strip().lower() for c in line.split('=', 1)[1].split(';')]
                    return 'calendar' in cats
    except OSError:
        return False
    return False


def _cal_is_calendar_desktop(path):
    base = os.path.basename(path)
    if base.startswith('cdemotif-'):          # the app's own wrappers, handled separately
        return False
    if _cal_is_blocked(base):
        return False
    # name match is cheap (no file read); category is the general 'any valid calendar' signal
    return _cal_name_match(base) or _cal_category_match(path)


def _cal_rank(path):
    base = os.path.basename(path).lower()
    for i, pref in enumerate(_CAL_PREFERENCE):
        if pref in base:
            return (i, base)
    return (len(_CAL_PREFERENCE), base)


def _detect_calendar_app(localappdir, localappdir_layout):
    """Best-effort calendar-app detection for the clock/date buttons. Returns a
    .desktop path, the ~-layout form for the local cdemotif-calendar wrapper, or
    'NOAPP'. Env-independent (no xdg-mime / XDG_* reliance) and refuses office
    suites that only handle text/calendar. See design notes above."""
    found = []
    for d in _cal_search_dirs(localappdir):
        for path in sorted(glob.glob(os.path.join(d, '*.desktop'))):
            if _cal_is_calendar_desktop(path):
                found.append(path)
    if found:
        found.sort(key=_cal_rank)
        print('Calendar app (best-effort detect): ' + found[0])
        return found[0]
    # fallback: the app's own cdemotif-calendar wrapper, if installed locally
    if os.path.isfile(os.path.join(localappdir, 'cdemotif-calendar.desktop')):
        return localappdir_layout + '/cdemotif-calendar.desktop'
    return 'NOAPP'


def generate(scriptpath,nitems):

    print(scriptpath)

    # init the application group dict (which will contain list of apps)
    for appGroup in application_groups:
        categoryDict[appGroup] = []

    # now let's look  into the app dirs ...'
    for appDir in applications_dirs:
        appDir += "/*.desktop"
        dtFiles = glob.glob(appDir)

        # process each .desktop file in dir
        for dtf in dtFiles:
            # the panel's own launchers (Install Icon, app finder, help, ...) are not apps
            skipFlag = os.path.basename(dtf).startswith('cdemotif-')
            for ifn in ignoreList:
                if dtf.find(ifn) >= 0:
                    skipFlag = True
            if skipFlag == False:
                process_dtfile(dtf,  categoryDict)


    #EXTRACT allapps DICT I NEED FROM THIS SCRIPT
    #and write to 'allaps' for reference
    allapps={}

    allappsfullpath=os.path.normpath(os.path.join(scriptpath,'allapps'))
    with open(allappsfullpath, 'w', encoding='utf-8') as f:
        appGroupLen = len(application_groups)
        for ag in range(appGroupLen ):
            catList = categoryDict[application_groups[ag]]
            if len(catList) < 1:
                continue                # don't create empty menus'
            group=application_groups[ag]
            f.write(group)
            f.write('\n')
            allapps[group]=[]
            for app in catList:
                f.write(app.fileName)
                f.write('\n')
                allapps[group].append(app.fileName)

    #allaps contains all found apps in freedesktop categories defined above

    #in preferredapps: put categories (or some of them) and apps (or some of them)
    #   in the preferred order to be displayed, if found. Eg we want gimp first and
    #   not the app 'hp04bla_register_printer_func_wifi_autothinge_incomprehensible_spaghetti'
    #   Just copy&paste the preferredapps from 'allaps' in the right order
    preferredappsfullpath=os.path.normpath(os.path.join(scriptpath,'preferredapps'))
    with open(preferredappsfullpath, 'r', encoding='utf-8') as f:lines=f.read().splitlines() 

    #read preferredapps into hash preferredapps[Category][i]=/desktopentry/path/bla.desktop
    preferredapps={}
    currentkey=''
    for l in lines:
        if re.search('/',l):
            preferredapps[currentkey].append(l)
        else:
            currentkey=l
            preferredapps[currentkey]=[]

    #extract canonical app name from a .desktop path for fuzzy matching
    #handles snap names like firefox_firefox.desktop -> firefox
    #handles flatpak names like org.mozilla.firefox.desktop -> firefox
    #handles regular names like firefox.desktop -> firefox
    def desktop_app_name(path):
        base=os.path.basename(path)
        base=re.sub(r'\.desktop$','',base)
        #snap: firefox_firefox -> take part after underscore
        if '_' in base:
            base=base.split('_')[-1]
        #flatpak/reverse-dns: org.mozilla.firefox -> take last part
        if '.' in base:
            base=base.split('.')[-1]
        return base.lower()

    #find the actual system path for a preferred app by fuzzy name matching
    def find_system_app(preferred_path, system_apps):
        #exact match first
        if preferred_path in system_apps:
            return preferred_path
        #fuzzy match by canonical app name
        pname=desktop_app_name(preferred_path)
        for sapp in system_apps:
            if desktop_app_name(sapp)==pname:
                return sapp
        return None

    #make hash 'final' with all apps, but put preferred apps first
    #hm hm if preferredapps are not found, they should be removed for different system
    preferredkeys=preferredapps.keys()
    final={}
    for key in allapps:
        #print(key)
        final[key]=[]
        if key in preferredkeys:
            #all apps present on system
            l1=allapps[key] 
            l2=[]
            #only use preferred apps that are present on system
            #uses fuzzy matching to find snap/flatpak variants
            for l in preferredapps[key]:
                match=find_system_app(l, l1)
                if match and match not in l2:
                    l2.append(match)
            #unimportant apps
            l1minusl2=[x for x in l1 if x not in l2]
            #put the preferred apps first
            final[key]+=l2
            final[key]+=l1minusl2
        else:
            final[key]=allapps[key]

    #chomped, dont want more than this in a drawer
    finalchomped={}
    nmax=nitems-2
    for key in final:
        finalchomped[key]=[]
        n=0
        for i in final[key]:
            finalchomped[key].append(i)
            if n>nmax:break
            n+=1

    #reverse, the most important one must be on the bottom of the drawer
    #thats were the mouse pointer is at opening time
    nmax=nitems-2
    for key in finalchomped:
        #drawerfile='drawers/'+key
        drawerfile=os.path.normpath(os.path.join('drawers',key))
        drawerfilefullpath=os.path.normpath(os.path.join(scriptpath,drawerfile))
        with open(drawerfilefullpath, 'w', encoding='utf-8') as f:
            n=0
            for i in reversed(finalchomped[key]):
                f.write(i)
                f.write('\n')
                if n>nmax:break
                n+=1

    # Map layout category names to DefaultApps categories
    _CATEGORY_TO_DEFAULTAPPS = {
        'Internet': 'browser',
        'FileManager': 'file-manager',
        'TerminalEmulator': 'terminal',
        'Multimedia': 'mixer',
        'Mixer': 'mixer',
        'Office': 'calendar',
        'DesktopSettings': 'settings',
        'Settings': 'settings',
        'Utilities': 'text-editor',
        'Graphics': 'image-viewer',
    }

    #/..../.desktop Drawer
    def drawerentry(key):
        if key in finalchomped and len(finalchomped[key]) > 0:
            return finalchomped[key][0]+' '+key
        # DefaultApps fallback: if scanning found nothing, try robust detection
        da_cat = _CATEGORY_TO_DEFAULTAPPS.get(key)
        if da_cat:
            fallback = DefaultApps.get_default_app(da_cat)
            if fallback:
                print(f'Layout: DefaultApps fallback for {key} -> {fallback}')
                return fallback+' '+key
        return 'NOAPP '+key
    #the web browser button prefers the system default browser (XFCE helpers.rc /
    #xdg-settings etc. via DefaultApps) so it tracks whatever the user set as their
    #default, instead of the fixed preferredapps order. Falls back to the normal
    #category scan when no default is resolvable.
    def browserentry(key):
        default = DefaultApps.get_default_app('browser')
        if default:
            print('Layout: default browser -> '+default)
            return default+' '+key
        return drawerentry(key)
    def addentry(entry):
        f.write(entry)
        f.write('\n')

    userhome=os.path.expanduser("~")
    localappdir=userhome+'/.local/share/applications'
    localappdir_layout='~/.local/share/applications'

    #auto-detect best available calendar app for the clock/date buttons.
    #Best-effort, env-independent scan of known app dirs (see _detect_calendar_app
    #above). Deliberately does NOT trust an xdg-mime "handles text/calendar" claim,
    #because DEs populate that unreliably and office suites hijack it for .ics.
    calendarapp=_detect_calendar_app(localappdir,localappdir_layout)
    print('Calendar app for clock/date: '+calendarapp)

    #defaultlayoutfile='defaultlayout'
    defaultlayoutfile=os.path.normpath(os.path.join(scriptpath,'layout'))
    with open(defaultlayoutfile, 'w', encoding='utf-8') as f:
        addentry('clock '+calendarapp+' NODRAWER')
        if 'Office' in finalchomped:
            addentry('date '+calendarapp+' Office')
        else:
            addentry('date '+calendarapp+' NODRAWER')
        addentry('launcher '+localappdir_layout+'/cdemotif-file-manager.desktop FileManager')
        addentry('launcher '+drawerentry('TerminalEmulator'))
        addentry('launcher '+browserentry('Internet'))
        addentry('workspacebuttons NOAPP NODRAWER')
        addentry('launcher '+localappdir_layout+'/cdemotif-printer.desktop System')
        #the cdemotif*.desktop are desktopentries pointing other apps,
        #but these will display with different icon (original cde icons) in the panel
        #see ~/.local/share/applications
        addentry('launcher '+localappdir_layout+'/cdemotif-settings.desktop DesktopSettings')
        addentry('launcher '+localappdir_layout+'/cdemotif-appfinder.desktop Utilities')
        addentry('launcher '+localappdir_layout+'/cdemotif-help.desktop Documentation')
        addentry('launcher '+drawerentry('Multimedia'))




