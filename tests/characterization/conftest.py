"""
Shared pytest fixtures + environment guards for the characterization suite.

These tests characterize the *legacy* `cde` color derivation. Two things must
be true for them to actually execute:

  1. The legacy code is importable (PyQt5 / Pillow / python-xlib present).
     -> On the Windows dev host this is FALSE, so the tests SKIP cleanly
        instead of erroring. Run them on a Linux/X11 host (WSL2/WSLg works).

  2. The golden fixture exists (produced by `capture_golden.py`).
     -> If missing, tests SKIP with a message telling you to capture first.

This keeps `pytest` runnable anywhere: it reports honest skips off-host and
real pass/fail on-host.
"""
from __future__ import annotations

import json
import os

import pytest

from _legacy_env import load_motifcolors

HERE = os.path.dirname(os.path.abspath(__file__))
GOLDEN_FILE = os.path.join(HERE, "golden", "color_derivation.json")


def _legacy_importable() -> bool:
    try:
        load_motifcolors()
        return True
    except Exception:
        return False


LEGACY_OK = _legacy_importable()

requires_legacy = pytest.mark.skipif(
    not LEGACY_OK,
    reason="legacy MotifColors not importable here (needs Linux/X11 + PyQt5/PIL/xlib)",
)


@pytest.fixture(scope="session")
def golden() -> dict:
    if not os.path.exists(GOLDEN_FILE):
        pytest.skip(
            "golden fixture missing — run `python tests/characterization/"
            "capture_golden.py` on a Linux/X11 host first"
        )
    with open(GOLDEN_FILE, "r", encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="session")
def motifcolors():
    if not LEGACY_OK:
        pytest.skip("legacy MotifColors not importable here")
    return load_motifcolors()
