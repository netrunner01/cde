# Characterization suite — Phase 1 (golden masters)

This is **Phase 1** of the modernization brief (`analysis/cde/MODERNIZATION_BRIEF.md`):
pin the legacy behavior with golden-master fixtures so every later refactor can
be proven equivalent. Approved 2026-07-07 (Phase 1 only).

## The one thing that surprised us

The full GUI app is X11-only (PyQt5 + python-xlib) — but the **behavior we're
pinning in Phase 1 is not**. Color derivation, theme-file text generation, and
drawer/layout generation are pure Python: the Qt/PIL/X11 imports at the top of
those modules are never called by the logic under test. So `_legacy_env.py`
**stubs the unused heavy imports**, and all three captures run **anywhere Python
runs — including Windows** — while executing the genuine legacy functions.

Where the legacy code shells out to Linux tools (`xdg-mime`, `ps`) or reads
`/usr/share/applications`, those calls resolve deterministically to `NOAPP`/`None`
off a Linux desktop — which is itself pinned. What that means is documented per
capture (see `manifest.md`). A real X11 host is still needed later for the
image/sprite generation and for Phase-6 UAT — not for this suite.

## What's covered

| Rules (BUSINESS_RULES.md) | Capture → golden | Tests |
|---|---|---|
| COLOR-1..7,10,11,12 | `capture_golden.py` → `color_derivation.json` (131 palettes) | `test_color_derivation.py` |
| THEME-1,2,3,7,10 | `capture_theme.py` → `theme_output.json` (4 palettes) | `test_theme_output.py` |
| PANEL-11,12,13,14,16 | `capture_layout.py` → `layout_output.json` (synthetic corpus) | `test_layout.py` |
| **D-1** (dark bs green←red) = FIX | flagged in color capture | `test_D1_...` (xfail → flips in Phase 3) |
| **D-2** (names→grey) = FIX | flagged in color capture | `test_D2_...` (xfail → flips in Phase 3) |

See `manifest.md` for what is intentionally out of scope (backdrop/sprite images,
live calendar/DE detection).

## Run it (any host — Windows or Linux)

```bash
# capture the oracles from the legacy code (writes golden/*.json)
python tests/characterization/capture_golden.py
python tests/characterization/capture_theme.py
python tests/characterization/capture_layout.py

# verify
pytest tests/characterization/ -v
```

If a golden file is missing, its tests SKIP with a message telling you to run
the matching capture — `pytest` never reports a false green.

## Rules of the road

- **Never hand-edit `golden/color_derivation.json`** — regenerate it with the
  capture script. It is the recorded truth of the legacy code.
- The two `xfail(strict=True)` tests encode the **D-1 / D-2 = FIX** decisions.
  They fail today *on purpose* (documenting the bug). When Phase 3 lands the
  fix, remove the `xfail` marker and they become permanent regression guards.
- Phase 1 only **reads** `legacy/cde/` — it does not modify it. Source changes
  start at Phase 2 (`/modernize-transform` on `MiscFun.py`), which is **not yet
  approved**.
