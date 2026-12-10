#
# CDE / Motif Theme for XFCE & GTK
# Copyright (C) 2026 Alex Smirnoff
# SPDX-License-Identifier: MIT OR GPL-3.0-or-later
#
"""
Default drawers leave out the panel's own cdemotif-*.desktop launchers.

The panel installs its own launchers (Install Icon, app finder, file manager,
help, printer, settings, calendar) into ~/.local/share/applications. They carry
ordinary categories (System;Utility;), so the category scan of
GenDefaultDrawersAndLayout.generate() put them into the Utilities and System
drawers as if they were apps.

Runs generate() on a copy of the characterization corpus plus such a launcher,
in the same pinned environment as tests/characterization/test_layout.py.

Run: pytest tests/test_default_drawers.py
"""
from __future__ import annotations

import os
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
CHAR = os.path.join(HERE, "characterization")
if CHAR not in sys.path:
    sys.path.insert(0, CHAR)

from _legacy_env import pinned_layout_env, setup_theme_env  # noqa: E402

CORPUS = os.path.join(CHAR, "fixtures_desktop")

LAUNCHER = """[Desktop Entry]
Name=Help
Exec=true
Icon=cdemotif-help
Type=Application
Categories=System;Utility;
"""


def test_panel_launchers_are_not_put_in_drawers(tmp_path):
    setup_theme_env()
    try:
        import GenDefaultDrawersAndLayout as G
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"layout generator not importable: {exc}")
    corpus = tmp_path / "apps"
    shutil.copytree(CORPUS, corpus)
    (corpus / "cdemotif-help.desktop").write_text(LAUNCHER)
    out = tmp_path / "config"
    (out / "drawers").mkdir(parents=True)
    shutil.copyfile(corpus / "preferredapps.sample", out / "preferredapps")

    saved_dirs = G.applications_dirs
    G.applications_dirs = [str(corpus)]
    try:
        with pinned_layout_env():
            G.generate(str(out), 12)
    finally:
        G.applications_dirs = saved_dirs

    drawers = {p.name: p.read_text() for p in (out / "drawers").iterdir()}
    assert "thunar.desktop" in drawers["Utilities"]          # the scan still works
    assert not any("cdemotif-help" in text for text in drawers.values())
    assert "cdemotif-help" not in (out / "allapps").read_text()
