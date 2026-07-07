#!/usr/bin/env python3
"""
Phase 1 golden-master capture for `cde` color derivation.

WHAT THIS DOES
--------------
Runs the *legacy* Motif color-derivation code over every `.dp` palette and
records the exact output as a JSON fixture. That fixture is the "oracle":
Phase 2+ refactors must reproduce it byte-for-byte, EXCEPT for the entries this
script flags as affected by defects D-1 / D-2 (which are decided = FIX and are
therefore *expected to change* in Phase 3).

WHY IT LIVES HERE AND NOT IN A TEST
-----------------------------------
Capturing the oracle means *running the legacy code*. The legacy code is
X11-only (PyQt5 + python-xlib) and cannot run on the Windows dev host, so this
is a standalone script you run ONCE on a Linux/X11 host (a WSL2/WSLg shell
counts) inside the app's virtualenv. It writes `golden/color_derivation.json`,
which the tests then load. Do not hand-edit the JSON.

HOW TO RUN (on a Linux/X11 host, in the app venv with PyQt5/PIL/python-xlib)
---------------------------------------------------------------------------
    python tests/characterization/capture_golden.py
    #   -> writes tests/characterization/golden/color_derivation.json

Then verify:
    pytest tests/characterization/ -v

This script only READS legacy code (imports it) — it never modifies
`legacy/cde/`. That is within the Phase-1 approval scope.
"""
from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import sys

from _legacy_env import LEGACY_SCRIPTS, REPO, ensure_importable, load_motifcolors

# --- locate the repo and the legacy source ---------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
PALETTE_DIR = os.path.join(REPO, "legacy", "cde", "palettes")
GOLDEN_DIR = os.path.join(HERE, "golden")
GOLDEN_FILE = os.path.join(GOLDEN_DIR, "color_derivation.json")

HEX6 = re.compile(r"^#[0-9a-f]{6}$")
HEX_BASE = re.compile(r"^#([0-9a-fA-F]{6}|[0-9a-fA-F]{12})$")


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", REPO, "rev-parse", "HEAD"], text=True
        ).strip()
    except Exception:
        return "unknown"


def _palette_flags(mc, lines: list[str]) -> dict:
    """Record which defects touch this palette, so Phase 3 knows exactly which
    golden entries are *expected to change* after the D-1/D-2 fixes.

    D-2: any base token that is not a 6- or 12-digit hex color (e.g. "Black")
         falls through to grey #8888... in encode16bpp — that entry will change.
    D-1: any colorset whose base is *dark* (brightness < XmCOLOR_DARK_THRESHOLD)
         AND not grey (r != g on the base) hits the red-into-green bottom-shadow
         bug — that set's bs_color will change.
    """
    bases = [ln for ln in lines[:8]]
    has_nonhex_base = any(not HEX_BASE.match(b or "") for b in bases)

    dark_nongrey = []
    for i, b in enumerate(bases, start=1):
        try:
            rgb = mc.bbpToRGB(mc.encode16bpp(b))
            if mc.Brightness(rgb) < mc.XmCOLOR_DARK_THRESHOLD and rgb[0] != rgb[1]:
                dark_nongrey.append(i)
        except Exception:
            # A malformed base is a D-2 case; D-1 detection is best-effort.
            pass

    return {
        "d2_nonhex_base": has_nonhex_base,          # bg becomes grey today
        "d1_dark_nongrey_sets": dark_nongrey,       # bs_color derived wrong today
    }


def main() -> int:
    stubbed = ensure_importable()
    try:
        mc = load_motifcolors()
    except Exception as exc:  # pragma: no cover - environment guard
        sys.stderr.write(
            "ERROR: could not import the legacy MotifColors derivation code.\n"
            f"  {type(exc).__name__}: {exc}\n\n"
            "Run this on a POSIX host (Linux, incl. WSL). The pure derivation\n"
            "path needs no PyQt5/PIL/X11 — heavy imports are stubbed.\n"
        )
        return 2
    if stubbed:
        print(f"  (stubbed unused heavy imports: {', '.join(stubbed)})")

    palettes = sorted(f for f in os.listdir(PALETTE_DIR) if f.endswith(".dp"))
    out = {
        "meta": {
            "purpose": "Phase 1 legacy golden master for color derivation",
            "captured_on": platform.platform(),
            "python": sys.version.split()[0],
            "legacy_commit": _git_commit(),
            "stubbed_imports": stubbed,
            "n_palettes": len(palettes),
            "note": (
                "Baseline of LEGACY output. Entries flagged d1_*/d2_* are "
                "expected to change in Phase 3 (D-1/D-2 = FIX)."
            ),
        },
        "palettes": {},
    }

    for name in palettes:
        path = os.path.join(PALETTE_DIR, name)
        with open(path, "r", encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        entry = {"flags": _palette_flags(mc, lines)}
        # readMotifColors2 mutates module globals and returns the flat dict.
        # Capture both color counts the UI allows (COLOR-22).
        for n in (8, 4):
            try:
                entry[f"n{n}"] = dict(mc.readMotifColors2(n, path))
            except Exception as exc:
                entry[f"n{n}"] = {"__error__": f"{type(exc).__name__}: {exc}"}
        out["palettes"][name] = entry

    os.makedirs(GOLDEN_DIR, exist_ok=True)
    with open(GOLDEN_FILE, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")

    n_d2 = sum(1 for p in out["palettes"].values() if p["flags"]["d2_nonhex_base"])
    n_d1 = sum(1 for p in out["palettes"].values() if p["flags"]["d1_dark_nongrey_sets"])
    print(f"Wrote {GOLDEN_FILE}")
    print(f"  palettes captured : {len(palettes)}")
    print(f"  D-2 affected      : {n_d2} (non-hex bases -> grey today)")
    print(f"  D-1 affected      : {n_d1} (dark non-grey sets -> wrong bs today)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
