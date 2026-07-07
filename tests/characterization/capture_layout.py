#!/usr/bin/env python3
"""
Phase 1 golden-master capture for default drawer/layout generation
(BUSINESS_RULES.md PANEL-11/12/13/14/16).

`GenDefaultDrawersAndLayout.generate()` scans `.desktop` dirs, categorizes apps,
orders them by a preferred list, chomps+reverses each drawer, and writes the
`layout` + `drawers/*` + `allapps` files. To make it DETERMINISTIC we:
  * point `applications_dirs` at a committed synthetic corpus
    (`fixtures_desktop/`) instead of the host's real /usr/share/applications, and
  * supply a fixed `preferredapps` file.

The environment-coupled bits (calendar auto-detect via `xdg-mime`, DE detection
via `ps`, user/`~/.local` + `/usr/share` `.desktop` candidates) are pinned to
`NOAPP`/`None` via `pinned_layout_env()` (empty HOME + blank PATH), so the
result is identical on the Windows dev box and a provisioned Linux/WSL host —
not dependent on which desktop tools/files happen to be installed. That means
this fixture pins the **catalog + drawer ordering logic** faithfully; it does
NOT characterize live calendar/DE detection (those get their own coverage when
their phase is scoped).

Absolute corpus paths in the output are normalized to `<CORPUS>` and separators
to `/`, so the golden is host-independent (capture on Windows == verify on WSL).

Run (anywhere Python runs):
    python tests/characterization/capture_layout.py
    #   -> writes tests/characterization/golden/layout_output.json
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile

from _legacy_env import REPO, pinned_layout_env, setup_theme_env

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS_DIR = os.path.join(HERE, "fixtures_desktop").replace("\\", "/")
PREFERRED_SRC = os.path.join(CORPUS_DIR, "preferredapps.sample")
GOLDEN_DIR = os.path.join(HERE, "golden")
GOLDEN_FILE = os.path.join(GOLDEN_DIR, "layout_output.json")
NITEMS = 12


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", REPO, "rev-parse", "HEAD"], text=True
        ).strip()
    except Exception:
        return "unknown"


def _normalize(text: str) -> str:
    return text.replace("\\", "/").replace(CORPUS_DIR, "<CORPUS>")


def main() -> int:
    setup_theme_env()  # stubs PIL/Qt/MiscFun + controllable Globals
    try:
        import GenDefaultDrawersAndLayout as G
    except Exception as exc:  # pragma: no cover
        sys.stderr.write(f"ERROR importing layout generator: {exc}\n")
        return 2

    # Deterministic input: only our synthetic corpus.
    G.applications_dirs = [CORPUS_DIR]

    scriptdir = tempfile.mkdtemp(prefix="cde_layout_")
    try:
        os.makedirs(os.path.join(scriptdir, "drawers"), exist_ok=True)
        shutil.copyfile(PREFERRED_SRC, os.path.join(scriptdir, "preferredapps"))

        with pinned_layout_env():
            G.generate(scriptdir, NITEMS)

        result = {"layout": None, "allapps": None, "drawers": {}}
        for fname in ("layout", "allapps"):
            path = os.path.join(scriptdir, fname)
            if os.path.exists(path):
                result[fname] = _normalize(open(path, encoding="utf-8").read())
        drawers_dir = os.path.join(scriptdir, "drawers")
        for dname in sorted(os.listdir(drawers_dir)):
            result["drawers"][dname] = _normalize(
                open(os.path.join(drawers_dir, dname), encoding="utf-8").read()
            )
    finally:
        shutil.rmtree(scriptdir, ignore_errors=True)

    out = {
        "meta": {
            "purpose": "Phase 1 legacy golden master for drawer/layout generation",
            "captured_on": platform.platform(),
            "python": sys.version.split()[0],
            "legacy_commit": _git_commit(),
            "nitems": NITEMS,
            "corpus": "tests/characterization/fixtures_desktop (8 synthetic .desktop)",
            "note": (
                "Catalog + drawer ordering pinned via synthetic corpus. Calendar/"
                "DE detection pinned to NOAPP/None via pinned_layout_env (empty "
                "HOME + blank PATH) — host-independent, not characterized live."
            ),
        },
        **result,
    }

    os.makedirs(GOLDEN_DIR, exist_ok=True)
    with open(GOLDEN_FILE, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print(f"Wrote {GOLDEN_FILE}")
    print(f"  drawers generated : {len(out['drawers'])} ({', '.join(out['drawers'])})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
