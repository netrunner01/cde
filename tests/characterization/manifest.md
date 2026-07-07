# Golden-master capture manifest — Phase 1

Tracks what the oracle covers and what still needs capturing on the Linux host.
Ordered by the P0 behavior contract in `analysis/cde/MODERNIZATION_BRIEF.md` §5.

## Captured

- [x] **Color derivation** (`capture_golden.py` → `golden/color_derivation.json`)
      — `readMotifColors2(n, palette)` for n∈{8,4} over all 131 `.dp` palettes.
      Covers COLOR-1,2,3,4,5,6,7,10,11,12. Pure computation, hand-verified.
      Per-palette D-1/D-2 flags recorded so Phase 3 knows which entries change.
- [x] **Theme files** (`capture_theme.py` → `golden/theme_output.json`) —
      `gengtk2colors`/`gengtk3colors`/`gengtk4css`/`genXfwmThemerc` for a 4-palette
      sample (Broica/FVWM/Black/White) + decor geometry `tbw/tth/tdh`.
      Covers THEME-1,2,3,7,10. GTK2 output preserves defect D-5 (`//n`).
- [x] **Drawers + layout** (`capture_layout.py` → `golden/layout_output.json`) —
      `GenDefaultDrawersAndLayout.generate` over the committed synthetic corpus
      (`fixtures_desktop/`, 8 apps) + `preferredapps`. Covers PANEL-11,12,13,14,16.
      Corpus paths normalized to `<CORPUS>` → host-independent.

All three capture scripts run on any host (no X11/PIL/Qt needed — heavy imports
are stubbed, environment-coupled calls resolve deterministically to NOAPP/None).

## Scope limits / still TODO (later phases, not required by Phase-1 approval)

- [ ] **Backdrop colorizing** (THEME-12) — `MotifColors.colorize_bg` on a source
      `.pm` → needs a real image path + would surface defect D-4 (missing line
      terminators). Deferred: touches image tooling; scope with its phase.
- [ ] **Recolored sprite sheets** (THEME-4) — `updateThemeImages` needs PIL +
      the real sprite PNGs; genuinely needs a provisioned host. Not pinned.
- [ ] **Live calendar / DE detection** (PANEL-1/2/15) — pinned to NOAPP/None in
      the layout harness (tools absent). Characterize live only if a phase
      touches that logic; needs a controlled Linux desktop.

## Determinism notes (for the person running capture)

- Pin ImageMagick out of the loop where possible — several paths branch on
  `convertversion`; record which version the host had in the fixture `meta`.
- Use a **fixed `.desktop` corpus** committed under `tests/characterization/
  fixtures_desktop/` for PANEL captures — do NOT scan the host's real
  `/usr/share/applications`, or the golden master won't reproduce elsewhere.
- Normalize `$HOME`-derived absolute paths to a placeholder before writing
  golden files.
