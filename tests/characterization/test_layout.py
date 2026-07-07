"""
Characterization + contract tests for default drawer/layout generation
(BUSINESS_RULES.md PANEL-11/12/13/14/16).

Uses the committed synthetic corpus in `fixtures_desktop/` so the output is
deterministic and host-independent. See `capture_layout.py` for scope caveats
(calendar/DE detection are not characterized live).
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile

import pytest

from _legacy_env import pinned_layout_env, setup_theme_env

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS_DIR = os.path.join(HERE, "fixtures_desktop").replace("\\", "/")
PREFERRED_SRC = os.path.join(CORPUS_DIR, "preferredapps.sample")
GOLDEN_FILE = os.path.join(HERE, "golden", "layout_output.json")


def _normalize(text: str) -> str:
    return text.replace("\\", "/").replace(CORPUS_DIR, "<CORPUS>")


@pytest.fixture(scope="module")
def layout_golden():
    if not os.path.exists(GOLDEN_FILE):
        pytest.skip("run `python tests/characterization/capture_layout.py` first")
    with open(GOLDEN_FILE, "r", encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def regenerated(layout_golden):
    setup_theme_env()
    try:
        import GenDefaultDrawersAndLayout as G
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"layout generator not importable: {exc}")
    G.applications_dirs = [CORPUS_DIR]

    scriptdir = tempfile.mkdtemp(prefix="cde_layout_test_")
    try:
        os.makedirs(os.path.join(scriptdir, "drawers"), exist_ok=True)
        shutil.copyfile(PREFERRED_SRC, os.path.join(scriptdir, "preferredapps"))
        with pinned_layout_env():
            G.generate(scriptdir, layout_golden["meta"]["nitems"])
        out = {"layout": None, "allapps": None, "drawers": {}}
        for fname in ("layout", "allapps"):
            p = os.path.join(scriptdir, fname)
            if os.path.exists(p):
                out[fname] = _normalize(open(p, encoding="utf-8").read())
        ddir = os.path.join(scriptdir, "drawers")
        for dname in sorted(os.listdir(ddir)):
            out["drawers"][dname] = _normalize(open(os.path.join(ddir, dname), encoding="utf-8").read())
        return out
    finally:
        shutil.rmtree(scriptdir, ignore_errors=True)


# --------------------------------------------------------------------------- #
# REGRESSION LOCK                                                             #
# --------------------------------------------------------------------------- #
def test_layout_matches_golden(layout_golden, regenerated):
    assert regenerated["layout"] == layout_golden["layout"], "layout drifted"
    assert regenerated["allapps"] == layout_golden["allapps"], "allapps drifted"
    assert regenerated["drawers"] == layout_golden["drawers"], "drawers drifted"


# --------------------------------------------------------------------------- #
# CONTRACT                                                                    #
# --------------------------------------------------------------------------- #
def test_category_aliases_applied(layout_golden):
    """PANEL-12: Network->Internet, AudioVideo->Multimedia, Utility->Utilities.
    Raw freedesktop category names must NOT appear as drawers."""
    drawers = layout_golden["drawers"]
    assert "Internet" in drawers and "Multimedia" in drawers and "Utilities" in drawers
    for raw in ("Network", "AudioVideo", "Utility", "WebBrowser"):
        assert raw not in drawers, f"raw category {raw} leaked as a drawer"


def test_multimedia_has_both_audiovideo_apps(layout_golden):
    """PANEL-11: both AudioVideo apps land in Multimedia."""
    mm = layout_golden["drawers"]["Multimedia"]
    assert "vlc.desktop" in mm and "pavucontrol.desktop" in mm


def test_preferred_app_is_bottom_of_drawer(layout_golden):
    """PANEL-13/14: preferred (firefox) present; drawers are written reversed so
    the preferred app sits on the last line (nearest the mouse)."""
    internet = layout_golden["drawers"]["Internet"].strip().splitlines()
    assert internet[-1].endswith("firefox.desktop")


def test_layout_skeleton(layout_golden):
    """PANEL-16: fixed front-panel layout order + workspacebuttons + Office date."""
    lines = [l for l in layout_golden["layout"].splitlines() if l.strip()]
    assert lines[0].startswith("clock ")
    assert lines[1].startswith("date ") and lines[1].endswith(" Office")  # Office drawer present
    assert any(l == "workspacebuttons NOAPP NODRAWER" for l in lines)
    tail_cats = [l.split()[-1] for l in lines if l.startswith("launcher ")]
    for cat in ("FileManager", "TerminalEmulator", "Internet", "System",
                "DesktopSettings", "Utilities", "Documentation", "Multimedia"):
        assert cat in tail_cats, f"layout missing {cat} launcher"


def test_calendar_is_noapp_in_harness(layout_golden):
    """Documents the harness scope: calendar/DE detection resolve to NOAPP here
    (tools absent) — this is pinned, not a live characterization."""
    assert layout_golden["layout"].splitlines()[0] == "clock NOAPP NODRAWER"
