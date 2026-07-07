"""
Characterization + contract tests for theme-file generation
(BUSINESS_RULES.md THEME-1/2/3/7/10).

  * REGRESSION LOCK — re-running the legacy generators reproduces the captured
                      golden text exactly.
  * CONTRACT        — structural guarantees of each output format, so a mapping
                      change is caught even if colors coincidentally match.
  * GEOMETRY        — THEME-7 decor dimensions.
  * D-5 marker      — documents the //n defect in GTK2 output (NOT in the fix
                      set; plain characterization so a future D-5 fix trips it).
"""
from __future__ import annotations

import json
import os
import types

import pytest

from _legacy_env import REPO, setup_theme_env

HERE = os.path.dirname(os.path.abspath(__file__))
GOLDEN_FILE = os.path.join(HERE, "golden", "theme_output.json")
PALETTE_DIR = os.path.join(REPO, "legacy", "cde", "palettes")


@pytest.fixture(scope="module")
def theme_golden():
    if not os.path.exists(GOLDEN_FILE):
        pytest.skip("run `python tests/characterization/capture_theme.py` first")
    with open(GOLDEN_FILE, "r", encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def regenerated(theme_golden):
    """Re-run the legacy generators for the sampled palettes; return
    {name: {gtk2_rc, gtk3_css, gtk4_css, xfwm_themerc}}."""
    inputs = theme_golden["meta"]["inputs"]
    g = setup_theme_env(inputs["font"], inputs["fontStyle"], inputs["fontSize"])
    try:
        import MotifColors
        import ThemeGtk
        import XfceDecor
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"legacy theme modules not importable: {exc}")

    import tempfile

    def gen(fn, opts):
        fd, path = tempfile.mkstemp(suffix=".txt")
        os.close(fd)
        try:
            fn(path, opts)
            return open(path, encoding="utf-8").read()
        finally:
            os.remove(path)

    out = {}
    for name in theme_golden["meta"]["palettes_sampled"]:
        g.colorshash = dict(
            MotifColors.readMotifColors2(inputs["ncolors"], os.path.join(PALETTE_DIR, name))
        )
        opts = types.SimpleNamespace(
            currentpalettefile=name,
            internalborderwidth=inputs["internalborderwidth"],
            ncolors=inputs["ncolors"],
        )
        out[name] = {
            "gtk2_rc": gen(ThemeGtk.gengtk2colors, opts),
            "gtk3_css": gen(ThemeGtk.gengtk3colors, opts),
            "gtk4_css": gen(ThemeGtk.gengtk4css, opts),
            "xfwm_themerc": gen(XfceDecor.genXfwmThemerc, opts),
            "_geometry": {
                "tbw": XfceDecor.tbw,
                "tth": XfceDecor.tth,
                "tdh": XfceDecor.tdh,
            },
        }
    return out


# --------------------------------------------------------------------------- #
# REGRESSION LOCK                                                             #
# --------------------------------------------------------------------------- #
def test_theme_output_matches_golden(theme_golden, regenerated):
    mismatches = []
    for name, files in theme_golden["themes"].items():
        for key, expected in files.items():
            if regenerated[name][key] != expected:
                mismatches.append(f"{name}:{key}")
    assert not mismatches, f"theme output drifted from golden: {mismatches}"


# --------------------------------------------------------------------------- #
# CONTRACT                                                                    #
# --------------------------------------------------------------------------- #
def test_gtk2_has_all_16_style_blocks(theme_golden):
    """THEME-1: 8 cde_style_N + 8 cde_style_sel_N blocks."""
    for name, files in theme_golden["themes"].items():
        rc = files["gtk2_rc"]
        for i in range(1, 9):
            assert f'style "cde_style_{i}"' in rc, f"{name} missing cde_style_{i}"
            assert f'style "cde_style_sel_{i}"' in rc, f"{name} missing sel_{i}"


def test_gtk3_and_gtk4_define_all_8_colorsets(theme_golden):
    """THEME-2/3: @define-color for each of bg/fg/ts/bs/sel over 8 sets."""
    for name, files in theme_golden["themes"].items():
        for key in ("gtk3_css", "gtk4_css"):
            css = files[key]
            for ch in ("bg", "fg", "ts", "bs", "sel"):
                n = css.count(f"@define-color {ch}_color_")
                assert n == 8, f"{name}:{key} has {n} {ch}_color defs, expected 8"


def test_themerc_has_required_keys(theme_golden):
    """THEME-10: xfwm themerc invariants."""
    for name, files in theme_golden["themes"].items():
        rc = files["xfwm_themerc"]
        for key in (
            "full_width_title=true",
            "button_offset=0",
            "button_spacing=0",
            "show_app_icon=false",
        ):
            assert key in rc, f"{name} themerc missing '{key}'"
        assert "active_color_1=" in rc and "inactive_color_1=" in rc


def test_themerc_title_offset_is_ibw_plus_2_over_2(theme_golden):
    """THEME-10: title_vertical_offset = (ibw+2)/2.0."""
    ibw = theme_golden["meta"]["inputs"]["internalborderwidth"]
    expected = f"title_vertical_offset_active={(ibw + 2) / 2.0}"
    for name, files in theme_golden["themes"].items():
        assert expected in files["xfwm_themerc"], f"{name}: {expected} not found"


# --------------------------------------------------------------------------- #
# GEOMETRY (THEME-7)                                                          #
# --------------------------------------------------------------------------- #
def test_decor_geometry(theme_golden):
    geo = theme_golden["geometry"]
    ibw, ith = geo["ibw"], geo["ith"]
    assert geo["tbw"] == ibw + 3
    assert geo["tth"] == ith + 3
    assert geo["tdh"] == geo["tbw"] + geo["tth"]


# --------------------------------------------------------------------------- #
# D-5 marker (characterization only — D-5 is NOT in the approved fix set)     #
# --------------------------------------------------------------------------- #
def test_D5_gtk2_color_scheme_still_has_slashslash_n(theme_golden):
    """Documents defect D-5: the GTK2 gtk-color-scheme uses `//n` not `\\n`.
    Not scheduled for fix (only D-1/D-2 are FIX). If a future change fixes D-5,
    this test trips as a reminder to update the golden + this note."""
    rc = theme_golden["themes"]["Broica.dp"]["gtk2_rc"]
    assert "//n" in rc
