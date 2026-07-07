"""
Make the *pure* legacy color-derivation code importable without its heavy
X11/Qt/PIL dependencies.

`MotifColors.py` imports PyQt5 / SpritesGtk2 / XfceDecor / Globals at module top
(and Globals pulls in ColorFun -> PIL, etc.). None of that is used by the color
DERIVATION path (`readMotifColors2`, `initcolors`, `Brightness`,
`CalculateColorsFor*`, `encode16bpp`, `bbpToRGB`, `rgbToHex`, `round_colors_6`)
— it's pure arithmetic on ints. So on a host without those libs (or without the
ability to apt-install them), we stub the unused imports and still run the
REAL derivation functions, byte-for-byte.

If the real libraries ARE importable (a fully provisioned host), nothing is
stubbed and the real modules load. The property tests (well-formed hex, fg is
pure black/white, 4-color collapse) will catch any case where a stub leaks into
the output, so this can't silently corrupt the oracle.
"""
from __future__ import annotations

import contextlib
import os
import shutil
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
LEGACY_SCRIPTS = os.path.join(REPO, "legacy", "cde", "scripts")

# Heavy imports at the top of MotifColors that the derivation path never calls.
# name -> attributes referenced via `from name import attr`.
_HEAVY = {
    "PyQt5": ["QtCore", "QtGui", "QtWidgets"],
    "SpritesGtk2": ["spriteLWHXYgtk2"],
    "XfceDecor": [],
    "Globals": [],
}


class _Dummy:
    """Returns itself for any attribute/call/index — enough to satisfy an
    unused import, and obvious if it ever leaks into real output."""

    def __getattr__(self, name):  # noqa: D401
        return _Dummy()

    def __call__(self, *args, **kwargs):
        return _Dummy()

    def __iter__(self):
        return iter(())

    def __getitem__(self, key):
        return _Dummy()

    def __repr__(self):
        return "<_Dummy stub>"


def _install_stub(name: str, attrs: list[str]) -> None:
    mod = types.ModuleType(name)
    for attr in attrs:
        setattr(mod, attr, _Dummy())
    mod.__getattr__ = lambda _n: _Dummy()  # PEP 562: satisfies `from mod import X`
    sys.modules[name] = mod


def ensure_importable() -> list[str]:
    """Put the legacy scripts on sys.path and stub any missing heavy dep.
    Returns the list of names that had to be stubbed ([] if all real)."""
    if LEGACY_SCRIPTS not in sys.path:
        sys.path.insert(0, LEGACY_SCRIPTS)
    stubbed: list[str] = []
    for name, attrs in _HEAVY.items():
        if name in sys.modules:
            continue
        try:
            __import__(name)
        except Exception:
            _install_stub(name, attrs)
            stubbed.append(name)
    return stubbed


def load_motifcolors():
    """Import and return the legacy MotifColors module (stubbing as needed)."""
    ensure_importable()
    import MotifColors  # noqa: E402

    return MotifColors


# Heavy libs the *theme-file text generators* never call (they only format
# strings from Globals.colorshash + Globals.font*). PIL is stubbed because
# XfceDecor imports it at module top for the sprite-drawing code we don't touch.
_THEME_HEAVY = {
    "PyQt5": ["QtCore", "QtGui", "QtWidgets"],
    "PIL": ["Image", "ImageQt", "ImageFilter", "ImageEnhance", "ImageDraw"],
    "MiscFun": [],
}


def setup_theme_env(font: str = "DejaVu Serif", fontStyle: str = "", fontSize: int = 14):
    """Prepare an environment where the legacy GTK/XFWM theme-file generators
    run with a **controllable Globals** and stubbed heavy libs.

    Returns the Globals module object — set `.colorshash` on it (the flat dict
    from `MotifColors.readMotifColors2`) before each generator call. The
    generator functions execute their real logic; only unused imports are
    stubbed and Globals holds exactly the dict the running app would hold, so
    the captured output is faithful.
    """
    if LEGACY_SCRIPTS not in sys.path:
        sys.path.insert(0, LEGACY_SCRIPTS)
    for name, attrs in _THEME_HEAVY.items():
        if name in sys.modules and not isinstance(sys.modules[name], types.ModuleType):
            continue
        if name in sys.modules:
            continue
        try:
            __import__(name)
        except Exception:
            _install_stub(name, attrs)

    g = types.ModuleType("Globals")
    g.colorshash = {}
    g.font = font
    g.fontStyle = fontStyle
    g.fontSize = fontSize
    sys.modules["Globals"] = g

    # Force a fresh bind of modules that capture `Globals` at import time, so
    # they see our controllable module regardless of earlier imports.
    for mod in ("XfceDecor", "ThemeGtk", "MotifColors"):
        sys.modules.pop(mod, None)
    return g


@contextlib.contextmanager
def pinned_layout_env():
    """Sandbox the environment so `GenDefaultDrawersAndLayout.generate()`'s
    env-coupled calendar/DE detection resolves deterministically on ANY host
    (the Windows dev box OR a provisioned Linux/WSL host), instead of depending
    on which desktop tools and `.desktop` files happen to be installed.

    generate() probes live desktop state three ways:
      * `xdg-mime`/`ps`/`dconf`/`gsettings` subprocesses,
      * `os.path.expanduser("~")/.local/share/applications/
        cdemotif-calendar.desktop`,
      * hardcoded `/usr/share/applications/<calendar>.desktop` candidates.

    The Phase-1 golden pins calendar/DE to NOAPP (they are not characterized
    live). We guarantee that by pointing HOME at an empty temp dir (so no user
    `.desktop` files are found) and blanking PATH (so the tool lookups raise
    FileNotFoundError and fall through to NOAPP) — reproducing the "no live
    desktop env" condition the original Windows capture ran under.

    Caveat: a system-wide calendar app installed under /usr/share/applications
    would still be detected — a genuine live-detection case the golden
    deliberately does not cover. Neither target host has one.
    """
    keys = ("HOME", "USERPROFILE", "PATH")
    saved = {k: os.environ.get(k) for k in keys}
    home = tempfile.mkdtemp(prefix="cde_pin_home_")
    try:
        os.environ["HOME"] = home
        os.environ["USERPROFILE"] = home
        os.environ["PATH"] = ""
        yield
    finally:
        for k in keys:
            if saved[k] is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = saved[k]
        shutil.rmtree(home, ignore_errors=True)
