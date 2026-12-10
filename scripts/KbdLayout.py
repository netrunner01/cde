#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""Keyboard layout flag for the CDE panel, right of the pager, level with the lock
(PagerColumn.Column places it).

Shows the flag of the active XKB layout group: xfce4-xkb-plugin's flag SVGs when they
are installed, else a drawn flag for common layouts, else the layout code as text.
Left click or the mouse wheel: next / previous layout. Right click: the list of
layouts and, when the desktop has one, its keyboard settings dialog. The layouts are
the X server's (_XKB_RULES_NAMES, as set by the desktop's keyboard settings or
setxkbmap). Switching locks the XKB group, as xfce4-xkb-plugin does. XKB is reached
through libX11 (ctypes), so no extra packages are needed. Without XKB (no X11
display, no libX11) or with no layouts known, the flag stays hidden.
"""
import ctypes
import ctypes.util
import os
import re
import shutil

from PyQt5 import QtCore, QtGui, QtWidgets
import Globals
from MiscFun import run_bg

XKB_USE_CORE_KBD = 0x0100
FLAG_DIRS = ['/usr/share/xfce4/xkb/flags']
RULES_LST = ['/usr/share/X11/xkb/rules/evdev.lst', '/usr/share/X11/xkb/rules/base.lst']


class _XkbStateRec(ctypes.Structure):
    _fields_ = [('group', ctypes.c_ubyte), ('locked_group', ctypes.c_ubyte),
                ('base_group', ctypes.c_ushort), ('latched_group', ctypes.c_short),
                ('mods', ctypes.c_ubyte), ('base_mods', ctypes.c_ubyte),
                ('latched_mods', ctypes.c_ubyte), ('locked_mods', ctypes.c_ubyte),
                ('compat_state', ctypes.c_ubyte), ('grab_mods', ctypes.c_ubyte),
                ('compat_grab_mods', ctypes.c_ubyte), ('lookup_mods', ctypes.c_ubyte),
                ('compat_lookup_mods', ctypes.c_ubyte), ('ptr_buttons', ctypes.c_ushort)]


class Xkb(object):
    """Own Xlib connection for XKB group state and the layout list."""
    def __init__(self):
        lib = ctypes.util.find_library('X11') or 'libX11.so.6'
        self.x = ctypes.CDLL(lib)
        self.x.XOpenDisplay.restype = ctypes.c_void_p
        self.x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        self.x.XkbGetState.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(_XkbStateRec)]
        self.x.XkbLockGroup.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
        self.x.XFlush.argtypes = [ctypes.c_void_p]
        self.x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        self.x.XDefaultRootWindow.restype = ctypes.c_ulong
        self.x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        self.x.XInternAtom.restype = ctypes.c_ulong
        self.x.XGetWindowProperty.argtypes = [
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long, ctypes.c_long, ctypes.c_int,
            ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
            ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p)]
        self.x.XFree.argtypes = [ctypes.c_void_p]
        self.dpy = self.x.XOpenDisplay(None)
        if not self.dpy:
            raise RuntimeError('cannot open display')

    def group(self):
        st = _XkbStateRec()
        if self.x.XkbGetState(self.dpy, XKB_USE_CORE_KBD, ctypes.byref(st)) != 0:
            return 0
        return st.group

    def lock_group(self, g):
        self.x.XkbLockGroup(self.dpy, XKB_USE_CORE_KBD, int(g))
        self.x.XFlush(self.dpy)

    def layouts(self):
        """[(layout, variant)] from _XKB_RULES_NAMES on the root window."""
        root = self.x.XDefaultRootWindow(self.dpy)
        atom = self.x.XInternAtom(self.dpy, b'_XKB_RULES_NAMES', 1)
        if not atom:
            return []
        t, f = ctypes.c_ulong(), ctypes.c_int()
        n, after, data = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_void_p()
        if self.x.XGetWindowProperty(self.dpy, root, atom, 0, 1024, 0, 0, ctypes.byref(t), ctypes.byref(f),
                                     ctypes.byref(n), ctypes.byref(after), ctypes.byref(data)) != 0 or not data:
            return []
        try:
            raw = ctypes.string_at(data, n.value) if f.value == 8 else b''
        finally:
            self.x.XFree(data)
        return parse_rules_names(raw)


def parse_rules_names(raw):
    """[(layout, variant)] from the bytes of _XKB_RULES_NAMES: rules, model, layouts,
    variants and options, each NUL-terminated; layouts and variants comma-separated."""
    parts = raw.decode('utf-8', 'replace').split('\0') + [''] * 5
    lays = [s.strip() for s in parts[2].split(',')]
    vars_ = [s.strip() for s in parts[3].split(',')] + [''] * len(lays)
    return [(l, vars_[i]) for i, l in enumerate(lays) if l]


_names = None


def layout_name(code, variant=''):
    """Human name from the XKB rules list ("English (US)"), or the code."""
    global _names
    if _names is None:
        _names = {}
        for f in RULES_LST:
            try:
                with open(f, encoding='utf-8', errors='replace') as fh:
                    lines = fh.readlines()
            except OSError:
                continue
            sec = None
            for line in lines:
                if line.startswith('!'):
                    sec = line[1:].strip()
                    continue
                m = re.match(r'\s+(\S+)\s+(.*)', line)
                if not m:
                    continue
                if sec == 'layout':
                    _names.setdefault(m.group(1), m.group(2).strip())
                elif sec == 'variant':
                    v = re.match(r'(\S+):\s*(.*)', m.group(2))
                    if v:
                        _names.setdefault('%s(%s)' % (v.group(1), m.group(1)), v.group(2).strip())
            break
    if variant:
        return _names.get('%s(%s)' % (code, variant), '%s (%s)' % (_names.get(code, code), variant))
    return _names.get(code, code)


# ------------------------------------------------------------------ flags
#: layout code -> drawing: ('h', stripes top..bottom) / ('v', stripes left..right) /
#: ('nordic', field, cross[, inner cross]); repeated colours give wider stripes.
#: Only flags that stay recognisable without emblems at this size.
FLAGS = {
    'de': ('h', ['#000000', '#dd0000', '#ffce00']),
    'ru': ('h', ['#ffffff', '#0039a6', '#d52b1e']),
    'ua': ('h', ['#0057b7', '#ffd700']),
    'pl': ('h', ['#ffffff', '#dc143c']),
    'at': ('h', ['#ed2939', '#ffffff', '#ed2939']),
    'nl': ('h', ['#ae1c28', '#ffffff', '#21468b']),
    'hu': ('h', ['#ce2939', '#ffffff', '#477050']),
    'bg': ('h', ['#ffffff', '#00966e', '#d62612']),
    'ee': ('h', ['#0072ce', '#000000', '#ffffff']),
    'lt': ('h', ['#fdb913', '#006a44', '#c1272d']),
    'lv': ('h', ['#9e3039', '#9e3039', '#ffffff', '#9e3039', '#9e3039']),
    'es': ('h', ['#aa151b', '#f1bf00', '#f1bf00', '#aa151b']),
    'fr': ('v', ['#0055a4', '#ffffff', '#ef4135']),
    'it': ('v', ['#009246', '#ffffff', '#ce2b37']),
    'be': ('v', ['#000000', '#fdda24', '#ef3340']),
    'ie': ('v', ['#169b62', '#ffffff', '#ff883e']),
    'ro': ('v', ['#002b7f', '#fcd116', '#ce1126']),
    'pt': ('v', ['#006600', '#006600', '#ff0000', '#ff0000', '#ff0000']),
    'ca': ('v', ['#d52b1e', '#ffffff', '#ffffff', '#d52b1e']),
    'se': ('nordic', '#006aa7', '#fecc00'),
    'fi': ('nordic', '#ffffff', '#002f6c'),
    'dk': ('nordic', '#c8102e', '#ffffff'),
    'no': ('nordic', '#ba0c2f', '#ffffff', '#00205b'),
    'is': ('nordic', '#02529c', '#ffffff', '#dc1e35'),
    'us': ('us',), 'gb': ('gb',), 'jp': ('jp',), 'ch': ('ch',), 'cz': ('cz',),
    'gr': ('gr',), 'br': ('br',), 'il': ('il',),
}


def _stripes(p, r, cols, vertical):
    n = len(cols)
    for i, c in enumerate(cols):
        if vertical:
            x0, x1 = r.x() + r.width() * i / n, r.x() + r.width() * (i + 1) / n
            p.fillRect(QtCore.QRectF(x0, r.y(), x1 - x0, r.height()), QtGui.QColor(c))
        else:
            y0, y1 = r.y() + r.height() * i / n, r.y() + r.height() * (i + 1) / n
            p.fillRect(QtCore.QRectF(r.x(), y0, r.width(), y1 - y0), QtGui.QColor(c))


def draw_flag(p, r, code):
    """Paint the flag of layout `code` into QRectF r; False if there is none."""
    for d in FLAG_DIRS:
        f = os.path.join(d, code + '.svg')
        if os.path.exists(f):
            try:
                from PyQt5 import QtSvg     # a separate package on some distributions
            except ImportError:
                break
            svg = QtSvg.QSvgRenderer(f)
            if svg.isValid():
                svg.render(p, r)
                return True
            break
    spec = FLAGS.get(code)
    if spec is None:
        return False
    kind = spec[0]
    W, H, x, y = r.width(), r.height(), r.x(), r.y()
    if kind in ('h', 'v'):
        _stripes(p, r, spec[1], kind == 'v')
    elif kind == 'nordic':
        p.fillRect(r, QtGui.QColor(spec[1]))
        t = H * (0.28 if len(spec) == 4 else 0.2)
        cx = x + W * 0.36
        p.fillRect(QtCore.QRectF(cx - t / 2, y, t, H), QtGui.QColor(spec[2]))
        p.fillRect(QtCore.QRectF(x, y + H / 2 - t / 2, W, t), QtGui.QColor(spec[2]))
        if len(spec) == 4:
            t2 = t * 0.5
            p.fillRect(QtCore.QRectF(cx - t2 / 2, y, t2, H), QtGui.QColor(spec[3]))
            p.fillRect(QtCore.QRectF(x, y + H / 2 - t2 / 2, W, t2), QtGui.QColor(spec[3]))
    elif kind == 'us':
        _stripes(p, r, ['#b22234', '#ffffff'] * 3 + ['#b22234'], False)
        p.fillRect(QtCore.QRectF(x, y, W * 0.42, H * 4 / 7), QtGui.QColor('#3c3b6e'))
    elif kind == 'gb':
        p.fillRect(r, QtGui.QColor('#012169'))
        p.save()
        p.setClipRect(r)
        for col, wd in (('#ffffff', H * 0.3), ('#c8102e', H * 0.12)):
            p.setPen(QtGui.QPen(QtGui.QColor(col), wd))
            p.drawLine(QtCore.QPointF(x, y), QtCore.QPointF(x + W, y + H))
            p.drawLine(QtCore.QPointF(x, y + H), QtCore.QPointF(x + W, y))
        p.restore()
        for col, t in (('#ffffff', H * 0.34), ('#c8102e', H * 0.2)):
            p.fillRect(QtCore.QRectF(x + W / 2 - t / 2, y, t, H), QtGui.QColor(col))
            p.fillRect(QtCore.QRectF(x, y + H / 2 - t / 2, W, t), QtGui.QColor(col))
    elif kind == 'jp':
        p.fillRect(r, QtGui.QColor('#ffffff'))
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor('#bc002d'))
        d = H * 0.6
        p.drawEllipse(QtCore.QRectF(x + W / 2 - d / 2, y + H / 2 - d / 2, d, d))
    elif kind == 'ch':
        p.fillRect(r, QtGui.QColor('#da291c'))
        a, b = H * 0.6, H * 0.2
        p.fillRect(QtCore.QRectF(x + W / 2 - b / 2, y + H / 2 - a / 2, b, a), QtGui.QColor('#ffffff'))
        p.fillRect(QtCore.QRectF(x + W / 2 - a / 2, y + H / 2 - b / 2, a, b), QtGui.QColor('#ffffff'))
    elif kind == 'cz':
        _stripes(p, r, ['#ffffff', '#d7141a'], False)
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor('#11457e'))
        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(x, y), QtCore.QPointF(x + W / 2, y + H / 2),
                                       QtCore.QPointF(x, y + H)]))
    elif kind == 'gr':
        _stripes(p, r, ['#0d5eaf', '#ffffff'] * 4 + ['#0d5eaf'], False)
        q = H * 5 / 9
        p.fillRect(QtCore.QRectF(x, y, q, q), QtGui.QColor('#0d5eaf'))
        p.fillRect(QtCore.QRectF(x + q * 0.4, y, q * 0.2, q), QtGui.QColor('#ffffff'))
        p.fillRect(QtCore.QRectF(x, y + q * 0.4, q, q * 0.2), QtGui.QColor('#ffffff'))
    elif kind == 'br':
        p.fillRect(r, QtGui.QColor('#009c3b'))
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor('#ffdf00'))
        m = H * 0.12
        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(x + W / 2, y + m), QtCore.QPointF(x + W - m * 1.4, y + H / 2),
                                       QtCore.QPointF(x + W / 2, y + H - m), QtCore.QPointF(x + m * 1.4, y + H / 2)]))
        p.setBrush(QtGui.QColor('#002776'))
        d = H * 0.42
        p.drawEllipse(QtCore.QRectF(x + W / 2 - d / 2, y + H / 2 - d / 2, d, d))
    elif kind == 'il':
        p.fillRect(r, QtGui.QColor('#ffffff'))
        for yy in (0.1, 0.78):
            p.fillRect(QtCore.QRectF(x, y + H * yy, W, H * 0.12), QtGui.QColor('#0038b8'))
        p.setPen(QtGui.QPen(QtGui.QColor('#0038b8'), max(1.0, H * 0.06)))
        p.setBrush(QtCore.Qt.NoBrush)
        s, cx, cy = H * 0.2, x + W / 2, y + H / 2
        for sgn in (1, -1):
            p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(cx, cy - sgn * s), QtCore.QPointF(cx + s * 0.87, cy + sgn * s / 2),
                                           QtCore.QPointF(cx - s * 0.87, cy + sgn * s / 2)]))
    else:
        return False
    return True


# ------------------------------------------------------------------ settings
#: the keyboard settings dialog per desktop (DefaultApps.detect_desktop_environment);
#: the first one installed is offered, none on other desktops
SETTINGS_COMMANDS = {
    'xfce': [['xfce4-keyboard-settings'], ['xfce4-settings-manager', '--dialog', 'keyboard-settings']],
    'lxqt': [['lxqt-config-input']],
}
_desktop = None


def settings_command(desktop=None):
    """argv of the desktop's keyboard settings dialog, or None."""
    global _desktop
    if desktop is None:
        if _desktop is None:
            try:
                import DefaultApps
                _desktop = DefaultApps.detect_desktop_environment()
            except Exception:
                _desktop = 'unknown'
        desktop = _desktop
    for argv in SETTINGS_COMMANDS.get(desktop, []):
        if shutil.which(argv[0]):
            return argv
    return None


# ------------------------------------------------------------------ widget
class KbdFlag(QtWidgets.QWidget):
    """The flag; PagerColumn.Column places it level with the lock. Hidden while no
    keyboard layouts are known (no XKB, or the X server names none)."""
    FLAG_W, FLAG_H = 20, 13        # in sprite pixels (scaled with the panel)
    POLL_MS = 300                  # the group is read this often
    RELOAD_TICKS = 15              # and the layout list every this many polls; while no
                                   # layouts are known, only the list, every
                                   # POLL_MS * RELOAD_TICKS

    def __init__(self, panel, parent, xkb=None):
        super().__init__(parent)
        self.panel = panel
        self.xkb = xkb
        self.lays, self.cur = [], 0
        self._ticks = 0
        if self.xkb is None:
            try:
                self.xkb = Xkb()
            except Exception as ex:
                print('keyboard flag: ' + repr(ex))
        if self.xkb is not None:
            try:
                self.lays = self.xkb.layouts()
                self.cur = self.xkb.group()
            except Exception as ex:
                print('keyboard flag: ' + repr(ex))
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.updateTip()
        self.setVisible(bool(self.lays))
        self._setPollInterval()
        if self.xkb is not None:
            self.timer.start()

    # state
    def _setPollInterval(self):
        self.timer.setInterval(self.POLL_MS if self.lays else self.POLL_MS * self.RELOAD_TICKS)

    def setLayouts(self, lays):
        if lays == self.lays:
            return
        self.lays = lays
        self.updateTip()
        self.setVisible(bool(lays))
        self._setPollInterval()
        self.update()

    def poll(self):
        if self.xkb is None:
            return
        try:
            if not self.lays:                  # hidden: only look for layouts (slow timer)
                self.setLayouts(self.xkb.layouts())
                if not self.lays:
                    return
            self._ticks += 1
            g = self.xkb.group()
            # a new group beyond the list: layouts were probably added, re-read now;
            # a group that stays beyond it waits for the regular re-read
            if self._ticks % self.RELOAD_TICKS == 0 or (g != self.cur and g >= len(self.lays)):
                self.setLayouts(self.xkb.layouts())
        except Exception:
            return
        if g != self.cur:
            self.cur = g
            self.updateTip()
            self.update()

    def current(self):
        if 0 <= self.cur < len(self.lays):
            return self.lays[self.cur]
        return ('', '')

    def updateTip(self):
        code, var = self.current()
        if not code:
            self.setToolTip('Keyboard layout')
            return
        tip = 'Keyboard: %s' % layout_name(code, var)
        if len(self.lays) > 1:
            tip += '\nClick or wheel: next layout, right click: all layouts'
        self.setToolTip(tip)

    def lock(self, g):
        if self.xkb is None:
            return
        try:
            self.xkb.lock_group(g)
        except Exception as ex:
            print('keyboard flag: ' + repr(ex))
        self.poll()

    def switch(self, delta):
        if len(self.lays) < 2:
            return
        self.lock((self.cur + delta) % len(self.lays))

    # input
    def mousePressEvent(self, e):
        if e.button() == QtCore.Qt.LeftButton:
            e.accept()

    def mouseReleaseEvent(self, e):
        e.accept()
        if e.button() == QtCore.Qt.LeftButton and self.rect().contains(e.pos()):
            self.switch(1)

    def wheelEvent(self, e):
        if QtWidgets.QApplication.keyboardModifiers() != QtCore.Qt.NoModifier:
            e.ignore()              # Ctrl/Shift+wheel: on to the panel (resize, sharpen)
            return
        e.accept()                  # a plain wheel switches layouts, not workspaces
        if e.angleDelta().y():
            self.switch(-1 if e.angleDelta().y() > 0 else 1)

    def menu(self):
        """The right-click menu: the layouts (the active one checked), then the
        desktop's keyboard settings if it has a dialog for them."""
        m = QtWidgets.QMenu(self)
        group = QtWidgets.QActionGroup(m)
        for i, (code, var) in enumerate(self.lays):
            a = m.addAction(self._icon(code), layout_name(code, var))
            a.setCheckable(True)
            a.setChecked(i == self.cur)
            if i == self.cur:
                f = a.font()
                f.setBold(True)
                a.setFont(f)
            group.addAction(a)
            a.triggered.connect(lambda checked=False, g=i: self.lock(g))
        cmd = settings_command()
        if cmd is not None:
            if self.lays:
                m.addSeparator()
            m.addAction('Keyboard settings...').triggered.connect(lambda checked=False, c=cmd: run_bg(c))
        return m

    def contextMenuEvent(self, e):
        e.accept()                  # not the panel's own menu
        m = self.menu()
        m.exec_(e.globalPos())
        m.deleteLater()

    def textFont(self, px):
        """The panel's font (Globals.font, set from opts.font) at px pixels, bold."""
        name = getattr(Globals, 'font', None) or getattr(getattr(self.panel, 'opts', None), 'font', None)
        f = QtGui.QFont(name) if name else QtGui.QFont()
        f.setPixelSize(max(7, int(px)))
        f.setBold(True)
        return f

    def _icon(self, code):
        pm = QtGui.QPixmap(20, 14)
        pm.fill(QtCore.Qt.transparent)
        p = QtGui.QPainter(pm)
        if not draw_flag(p, QtCore.QRectF(0, 0, 20, 14), code):
            p.setFont(self.textFont(11))
            p.setPen(self.palette().color(QtGui.QPalette.Text))
            p.drawText(pm.rect(), QtCore.Qt.AlignCenter, code[:3].upper())
        p.end()
        return QtGui.QIcon(pm)

    # painting: the flag in a thin sunken CDE frame
    def paintEvent(self, e):
        p = QtGui.QPainter(self)
        r = self.rect()
        try:
            pc = int(getattr(self.panel.opts, 'panelcolor', 5))
            ts = QtGui.QColor(Globals.colorshash['ts_color_%d' % pc])
            bs = QtGui.QColor(Globals.colorshash['bs_color_%d' % pc])
            bg = QtGui.QColor(Globals.colorshash['bg_color_%d' % pc])
            fg = QtGui.QColor(Globals.colorshash['fg_color_%d' % pc])
        except Exception:
            ts, bs, bg, fg = QtGui.QColor('#ffffff'), QtGui.QColor('#404040'), QtGui.QColor('#a0a0a0'), QtGui.QColor('#000000')
        inner = QtCore.QRectF(r.adjusted(1, 1, -1, -1))
        code = self.current()[0]
        p.setRenderHint(QtGui.QPainter.Antialiasing, False)
        if not code or not draw_flag(p, inner, code):
            p.fillRect(inner, bg)
            p.setFont(self.textFont(inner.height() * 0.8))
            p.setPen(fg)
            p.drawText(inner, QtCore.Qt.AlignCenter, (code or '??')[:3].upper())
        p.setPen(bs)
        p.drawLine(0, 0, r.width() - 1, 0)
        p.drawLine(0, 0, 0, r.height() - 1)
        p.setPen(ts)
        p.drawLine(0, r.height() - 1, r.width() - 1, r.height() - 1)
        p.drawLine(r.width() - 1, 0, r.width() - 1, r.height() - 1)
        p.end()
