"""
Unit tests for the best-effort calendar-app detection in
`GenDefaultDrawersAndLayout` (the app the clock/date front-panel buttons launch).

Host-independent: `setup_theme_env()` stubs the generator's heavy GUI deps so
this imports and runs on Windows OR Linux, then the tests exercise the pure
matcher and `_detect_calendar_app()` against a synthetic .desktop corpus (no
dependence on what calendar apps happen to be installed).

Covers the design (see the module docstring / calendar-detection-design memory):
  * name-variation coverage across XFCE / MATE / LXQt / TDE (reverse-DNS aware),
  * companion-launcher and office-suite rejection (the LibreOffice/OpenOffice trap),
  * "any valid, compatible calendar app is ok" via Categories=Calendar,
  * best-effort ranking + graceful NOAPP fallback.
"""
from __future__ import annotations

import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
CHAR = os.path.join(HERE, "characterization")
if CHAR not in sys.path:
    sys.path.insert(0, CHAR)

from _legacy_env import setup_theme_env  # noqa: E402


@pytest.fixture(scope="module")
def G():
    setup_theme_env()
    try:
        import GenDefaultDrawersAndLayout as _G
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"layout generator not importable: {exc}")
    return _G


# --------------------------------------------------------------------------- #
# name-leg: variations across the four target DEs must all match               #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("basename", [
    # XFCE (Orage) — incl. the reverse-DNS form Ubuntu ships
    "org.xfce.orage.desktop", "orage.desktop", "xfcalendar.desktop",
    # MATE / cross-desktop GTK
    "org.gnome.Calendar.desktop", "gnome-calendar.desktop",
    "org.gnome.California.desktop", "osmo.desktop",
    # LXQt (gsimplecal + Qt calendars)
    "gsimplecal.desktop", "org.kde.merkuro.calendar.desktop", "org.kde.korganizer.desktop",
    # TDE (KOrganizer, various packagings)
    "korganizer.desktop", "kde-korganizer.desktop", "tde-korganizer.desktop",
])
def test_name_matches_known_calendars(G, basename):
    assert G._cal_name_match(basename) is True


@pytest.mark.parametrize("basename", [
    "org.xfce.orage-settings.desktop",   # Orage preferences dialog (companion)
    "korganizer-import.desktop",          # KOrganizer import tool (companion)
    "storage-manager.desktop",            # 'orage' substring but not a calendar
    "libreoffice-calc.desktop",           # office (the classic trap)
    "openoffice.org-calc.desktop", "ooo-calc.desktop", "soffice.desktop",
    "onlyoffice-desktopeditors.desktop",
    "thunderbird.desktop", "org.kde.kontact.desktop",   # PIM shells, not a calendar
    "cdemotif-file-manager.desktop",
])
def test_name_rejects_non_calendars(G, basename):
    assert G._cal_name_match(basename) is False


# --------------------------------------------------------------------------- #
# category-leg: "any valid, compatible calendar app is ok"                     #
# --------------------------------------------------------------------------- #
def _write_desktop(directory, name, categories=None, mimetype=None):
    p = os.path.join(directory, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write("[Desktop Entry]\nType=Application\nName=%s\nExec=x\n" % name)
        if categories is not None:
            f.write("Categories=%s\n" % categories)
        if mimetype is not None:
            f.write("MimeType=%s\n" % mimetype)
    return p


def test_category_accepts_unknown_named_calendar(G, tmp_path):
    # A calendar we never listed by name, accepted purely because it
    # self-declares the freedesktop Calendar category.
    p = _write_desktop(str(tmp_path), "io.novel.ZephyrTime.desktop", "Office;Calendar;GTK;")
    assert G._cal_category_match(p) is True
    assert G._cal_is_calendar_desktop(p) is True


def test_category_rejects_office_lookalike(G, tmp_path):
    p = _write_desktop(str(tmp_path), "net.example.Sheet.desktop", "Office;Spreadsheet;")
    assert G._cal_category_match(p) is False
    assert G._cal_is_calendar_desktop(p) is False


def test_office_is_rejected_even_if_it_claims_calendar(G, tmp_path):
    # Belt-and-suspenders: an office suite that (wrongly) declares Calendar AND
    # registers text/calendar is still rejected by the blocklist.
    p = _write_desktop(str(tmp_path), "libreoffice-calc.desktop",
                       "Office;Spreadsheet;Calendar;", "text/calendar;")
    assert G._cal_is_calendar_desktop(p) is False


# --------------------------------------------------------------------------- #
# end-to-end detection: ranking, NOAPP fallback, cdemotif wrapper              #
# --------------------------------------------------------------------------- #
def test_detect_prefers_ranked_calendar(G, tmp_path, monkeypatch):
    d = str(tmp_path)
    _write_desktop(d, "org.gnome.Calendar.desktop", "GNOME;GTK;Office;Calendar;")
    _write_desktop(d, "org.xfce.orage.desktop", "X-XFCE;Office;Calendar;")
    _write_desktop(d, "net.example.Sheet.desktop", "Office;Spreadsheet;")  # ignored
    monkeypatch.setattr(G, "_cal_search_dirs", lambda localappdir: [d])
    got = G._detect_calendar_app(d, "~/.local/share/applications")
    assert got == os.path.join(d, "org.xfce.orage.desktop")  # orage outranks gnome-calendar


def test_detect_returns_noapp_when_none_qualify(G, tmp_path, monkeypatch):
    d = str(tmp_path)
    _write_desktop(d, "net.example.Sheet.desktop", "Office;Spreadsheet;")
    _write_desktop(d, "libreoffice-calc.desktop", "Office;Spreadsheet;", "text/calendar;")
    monkeypatch.setattr(G, "_cal_search_dirs", lambda localappdir: [d])
    assert G._detect_calendar_app(d, "~/.local/share/applications") == "NOAPP"


def test_detect_falls_back_to_cdemotif_wrapper(G, tmp_path, monkeypatch):
    d = str(tmp_path)
    # only the app's own wrapper present, no real calendar -> ~-layout form
    _write_desktop(d, "cdemotif-calendar.desktop", "Office;Calendar;")
    monkeypatch.setattr(G, "_cal_search_dirs", lambda localappdir: [d])
    got = G._detect_calendar_app(d, "~/.local/share/applications")
    assert got == "~/.local/share/applications/cdemotif-calendar.desktop"
