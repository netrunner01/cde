#!/usr/bin/env python3
"""
Phase 1 golden-master capture for theme-file generation (THEME-1/2/3/7/10).

Captures the exact text the legacy generators emit for a representative sample
of palettes:
  * GTK2  cdecolors.rc          (ThemeGtk.gengtk2colors)   THEME-1
  * GTK3  cdecolors.css         (ThemeGtk.gengtk3colors)   THEME-2
  * GTK4  cdecolors.css         (ThemeGtk.gengtk4css)      THEME-3
  * XFWM4 themerc               (XfceDecor.genXfwmThemerc)  THEME-10
  * XFWM4 decor geometry        (XfceDecor.tbw/tth/tdh)     THEME-7

The generators only format strings from `Globals.colorshash` +
`Globals.font*`, so they run without X11/PIL/Qt — those imports are stubbed
(see `_legacy_env.setup_theme_env`). Output is faithful (real generator logic).

The captured GTK2 output intentionally contains defect **D-5** (`//n` instead
of `\\n` in the gtk-color-scheme line). D-5 is NOT in the approved fix set
(only D-1/D-2 are FIX), so it is recorded as-is.

Run (anywhere Python runs — no display needed):
    python tests/characterization/capture_theme.py
    #   -> writes tests/characterization/golden/theme_output.json
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import tempfile
import types

from _legacy_env import REPO, setup_theme_env

HERE = os.path.dirname(os.path.abspath(__file__))
PALETTE_DIR = os.path.join(REPO, "legacy", "cde", "palettes")
GOLDEN_DIR = os.path.join(HERE, "golden")
GOLDEN_FILE = os.path.join(GOLDEN_DIR, "theme_output.json")

# Representative palettes — one per derivation branch feeding the theme mapping:
#   Broica = medium (default), FVWM = dark (D-1), Black = non-hex (D-2), White = light
SAMPLE = ["Broica.dp", "FVWM.dp", "Black.dp", "White.dp"]

# Fixed generator inputs — recorded in meta so the golden is reproducible.
INPUTS = {
    "font": "DejaVu Serif",
    "fontStyle": "",
    "fontSize": 14,
    "internalborderwidth": 3,
    "ncolors": 8,
}


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", REPO, "rev-parse", "HEAD"], text=True
        ).strip()
    except Exception:
        return "unknown"


def _generate_to_str(fn, opts) -> str:
    """Run a legacy generator that writes to a path; return the written text."""
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    try:
        fn(path, opts)
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    finally:
        os.remove(path)


def main() -> int:
    g = setup_theme_env(INPUTS["font"], INPUTS["fontStyle"], INPUTS["fontSize"])
    try:
        import MotifColors
        import ThemeGtk
        import XfceDecor
    except Exception as exc:  # pragma: no cover - environment guard
        sys.stderr.write(f"ERROR importing legacy theme modules: {exc}\n")
        return 2

    themes = {}
    for name in SAMPLE:
        path = os.path.join(PALETTE_DIR, name)
        g.colorshash = dict(MotifColors.readMotifColors2(INPUTS["ncolors"], path))
        opts = types.SimpleNamespace(
            currentpalettefile=name,
            internalborderwidth=INPUTS["internalborderwidth"],
            ncolors=INPUTS["ncolors"],
        )
        themes[name] = {
            "gtk2_rc": _generate_to_str(ThemeGtk.gengtk2colors, opts),
            "gtk3_css": _generate_to_str(ThemeGtk.gengtk3colors, opts),
            "gtk4_css": _generate_to_str(ThemeGtk.gengtk4css, opts),
            "xfwm_themerc": _generate_to_str(XfceDecor.genXfwmThemerc, opts),
        }

    geometry = {
        "ibw": XfceDecor.ibw,
        "ith": XfceDecor.ith,
        "tbw": XfceDecor.tbw,
        "tth": XfceDecor.tth,
        "tdh": XfceDecor.tdh,
    }

    out = {
        "meta": {
            "purpose": "Phase 1 legacy golden master for theme-file generation",
            "captured_on": platform.platform(),
            "python": sys.version.split()[0],
            "legacy_commit": _git_commit(),
            "inputs": INPUTS,
            "palettes_sampled": SAMPLE,
            "note": "GTK2 output contains defect D-5 (//n) by design — not in fix set.",
        },
        "geometry": geometry,
        "themes": themes,
    }

    os.makedirs(GOLDEN_DIR, exist_ok=True)
    with open(GOLDEN_FILE, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print(f"Wrote {GOLDEN_FILE}")
    print(f"  palettes sampled : {len(SAMPLE)} ({', '.join(SAMPLE)})")
    print(f"  geometry         : tbw={geometry['tbw']} tth={geometry['tth']} tdh={geometry['tdh']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
