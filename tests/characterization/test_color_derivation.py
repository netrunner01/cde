"""
Characterization + property tests for the CDE/Motif color derivation
(BUSINESS_RULES.md COLOR-1..12). These pin the *current* behavior so any
Phase 2+ refactor is provably equivalent — with two deliberate exceptions,
D-1 and D-2, which are decided = FIX and are asserted as
"legacy-today / must-change-in-Phase-3".

Layers:
  * REGRESSION LOCK  — a fresh run of the legacy code must equal the captured
                       golden master (proves the fixture is faithful and locks
                       it for the refactor). Needs the legacy host.
  * PROPERTIES       — invariants that hold for every palette regardless of
                       exact values (COLOR-3, COLOR-10, COLOR-11).
  * DEFECT MARKERS   — D-1 / D-2: assert the buggy legacy output today, marked
                       xfail(strict) against the *fixed* expectation so Phase 3
                       flips them from xfail to pass.
"""
from __future__ import annotations

import re

import pytest

from conftest import requires_legacy

HEX6 = re.compile(r"^#[0-9a-f]{6}$")
GREY = "#888888"  # encode16bpp fallback -> round_colors_6 -> #888888 (D-2)
CHANNELS = ("bg", "fg", "ts", "bs", "sel")


def _all_color_values(colorset: dict):
    for key, val in colorset.items():
        if key.startswith(("bg_", "fg_", "ts_", "bs_", "sel_")):
            yield key, val


# --------------------------------------------------------------------------- #
# REGRESSION LOCK                                                             #
# --------------------------------------------------------------------------- #
@requires_legacy
def test_regression_lock_matches_golden(golden, motifcolors):
    """A fresh legacy run reproduces the captured golden master exactly.

    This is the core Phase-1 assertion: it proves the oracle is deterministic
    and faithful. In Phase 2 (MiscFun) it must still pass unchanged; in Phase 3
    the D-1/D-2 entries are the *only* ones allowed to differ.
    """
    import os

    palette_dir = os.path.join(
        os.path.dirname(motifcolors.__file__), "..", "palettes"
    )
    mismatches = []
    for name, entry in golden["palettes"].items():
        path = os.path.join(palette_dir, name)
        for n in (8, 4):
            expected = entry.get(f"n{n}")
            if not expected or "__error__" in expected:
                continue
            actual = dict(motifcolors.readMotifColors2(n, path))
            if actual != expected:
                mismatches.append(f"{name} n{n}")
    assert not mismatches, f"legacy output drifted from golden: {mismatches[:10]}"


# --------------------------------------------------------------------------- #
# PROPERTIES (hold for every palette)                                        #
# --------------------------------------------------------------------------- #
def test_every_color_is_wellformed_rrggbb(golden):
    """COLOR-10: after round_colors_6 every value is a 6-digit lowercase hex."""
    bad = []
    for name, entry in golden["palettes"].items():
        for n in (8, 4):
            cs = entry.get(f"n{n}")
            if not cs or "__error__" in cs:
                continue
            for key, val in _all_color_values(cs):
                if not HEX6.match(val):
                    bad.append(f"{name} n{n} {key}={val}")
    assert not bad, f"malformed colors: {bad[:10]}"


def test_foreground_is_pure_black_or_white(golden):
    """COLOR-3: fg is chosen as black or white by a brightness threshold."""
    bad = []
    for name, entry in golden["palettes"].items():
        for n in (8, 4):
            cs = entry.get(f"n{n}")
            if not cs or "__error__" in cs:
                continue
            for i in range(1, 9):
                fg = cs.get(f"fg_color_{i}")
                if fg not in ("#000000", "#ffffff"):
                    bad.append(f"{name} n{n} fg_color_{i}={fg}")
    assert not bad, f"foreground not pure b/w: {bad[:10]}"


def test_four_color_mode_collapses_sets_5678_to_2(golden):
    """COLOR-11: in 4-color mode, colorsets 5/6/7/8 equal colorset 2."""
    bad = []
    for name, entry in golden["palettes"].items():
        cs = entry.get("n4")
        if not cs or "__error__" in cs:
            continue
        for ch in CHANNELS:
            base = cs.get(f"{ch}_color_2")
            for i in (5, 6, 7, 8):
                if cs.get(f"{ch}_color_{i}") != base:
                    bad.append(f"{name} {ch}_color_{i}!={ch}_color_2")
    assert not bad, f"4-color collapse violated: {bad[:10]}"


# --------------------------------------------------------------------------- #
# DEFECT MARKERS — decided FIX, so these document today's bug and will flip    #
# from xfail(strict) to pass in Phase 3.                                       #
# --------------------------------------------------------------------------- #
def _d2_palettes(golden):
    return [n for n, e in golden["palettes"].items() if e["flags"]["d2_nonhex_base"]]


def test_D2_nonhex_bases_are_grey_today(golden):
    """D-2 (characterization): today, non-hex base tokens like 'Black' render
    as grey #888888. This documents the bug we are about to fix."""
    d2 = _d2_palettes(golden)
    if not d2:
        pytest.skip("no non-hex-base palettes captured")
    # At least Black.dp / BlackWhite.dp / White.dp are expected here.
    offenders = 0
    for name in d2:
        cs = golden["palettes"][name].get("n8", {})
        if cs.get("bg_color_1") == GREY:
            offenders += 1
    assert offenders > 0, "expected some D-2 palettes to be grey in the baseline"


@pytest.mark.xfail(
    strict=True,
    reason="D-2 = FIX (Phase 3): Black/White must resolve to real colors, not grey",
)
def test_D2_black_palette_resolves_to_real_black(golden):
    """POST-FIX expectation. Fails today (grey), must pass after Phase 3 adds
    name->RGB resolution. When Phase 3 lands, remove the xfail marker."""
    black = golden["palettes"].get("Black.dp", {}).get("n8", {})
    if not black:
        pytest.skip("Black.dp not captured")
    assert black.get("bg_color_1") == "#000000"


@pytest.mark.xfail(
    strict=True,
    reason="D-1 = FIX (Phase 3): dark-bg bottom-shadow green must derive from "
    "green, not red",
)
@requires_legacy
def test_D1_dark_bottom_shadow_uses_green_channel(golden, motifcolors):
    """POST-FIX expectation for D-1. Today `bs_color[1]` is computed from the
    RED input channel (MotifColors.py:153). After the fix it must come from the
    GREEN channel. We recompute the correct value and compare.

    Fails today (proving the bug); flips to pass once Phase 3 fixes line 153.
    """
    mc = motifcolors
    # Find one captured dark, non-grey colorset to check.
    target = None
    for name, entry in golden["palettes"].items():
        sets = entry["flags"]["d1_dark_nongrey_sets"]
        if sets:
            target = (name, sets[0])
            break
    if target is None:
        pytest.skip("no dark non-grey colorset captured to exercise D-1")

    name, setno = target
    import os

    palette_dir = os.path.join(os.path.dirname(mc.__file__), "..", "palettes")
    lines = open(os.path.join(palette_dir, name), encoding="utf-8").read().splitlines()
    base = mc.bbpToRGB(mc.encode16bpp(lines[setno - 1]))
    # Correct green bottom-shadow: derived from base green, dark formula.
    green = base[1]
    green += mc.XmCOLOR_DARK_BS_FACTOR * (mc.XmMAX_SHORT - green) / 100.0
    expected_green_byte = mc.rgbToHex([0, green, 0])[3:5]  # high byte of green

    cs = mc.readMotifColors2(8, os.path.join(palette_dir, name))
    actual_green_byte = cs[f"bs_color_{setno}"][3:5]
    assert actual_green_byte == expected_green_byte
