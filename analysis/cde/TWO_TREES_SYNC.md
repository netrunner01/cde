# Two-Trees Sync Verification

**Date:** 2026-07-09
**Branch:** `phase3-color-fixes` (head `ad48129` at time of verification)
**Status:** Promotion is **SAFE** — no runtime file is silently dropped.

## Background: how the trees relate

The repository carries two copies of the product:

- **Root tree** (`./`) — what `startpanel` currently runs and what has historically
  shipped. Holds the un-modernized originals plus a few directly-applied fixes.
- **Modernized tree** (`legacy/cde/`) — the target of the modernization work
  (Phases 2–5, the performance pass, the NsCDE install fix, docs consolidation,
  the theme-discovery fixes).

### The promotion / test process

The shipped artifact is produced by:

1. Copy the whole tree.
2. Delete everything in root **except** `/legacy`.
3. Move everything in `/legacy/cde` **up to root**.
4. `tar` + `gzip`, then test.

**Consequence:** the shipped tree *is exactly the contents of `legacy/cde/`.*
Therefore the correct sync question is **not** "are the two trees identical" — it
is:

> Does `legacy/cde/` contain everything the runtime product needs, so that when it
> becomes root nothing is lost, and are the overlapping files the intended
> (modernized) versions?

Any file that exists at root but is **missing from `legacy/cde/`** is silently
**lost** on promotion — that is the real risk this document verifies against.

## Method

A hash-level three-way comparison (SHA-256 of every file) between the root tree
and `legacy/cde/`, excluding dev-only top-level directories that legitimately live
only at root and are **not** part of the shipped product:

```
.git  legacy  .venv  venv  .venv1  .idea  __pycache__  .pytest_cache
.claude  analysis  tests
```

## Results

| Category | Count | Meaning |
|----------|------:|---------|
| Common (identical) | 8071 | present in both, byte-identical |
| Differing content | 17 | present in both, different bytes |
| Legacy-only | 5 | added to root on promotion |
| Root-only | 185 | **lost** on promotion |

### Root-only (185) — every one is an *intended* absence

| Count | Files | Why safe to lose |
|------:|-------|------------------|
| 167 | `gtk-2.0/bak/**` | dead backup dirs (audit deletion, commit `58fc763`) |
| 12  | `gtk-3.20/widgets.jos.{2..8}.css`, `gtk-3.16/widgets.jos.{3,4}.css`, `gtk-3.20/gtk.test.css`, `gtk-3.20/process.1.py`, `scripts/CdePanel/xpm/unknown.1.png` | unreferenced dead dev-iteration variants. Only the **base** `widgets.jos.css` (present in both trees) is referenced — by the `.vimrc` / `go` / `process.py` CSS-build tooling, not the numbered variants |
| 2   | `README.txt`, `TERMUX_FEASIBILITY_ANALYSIS.md` | consolidated into `README.md` (commit `60ab5ca`) |
| 1   | `gtk-3.0` (a 0-byte **file**) | the theme-discovery bug — replaced by legacy's real `gtk-3.0/gtk.css` directory |
| 2   | `scripts/cstringio_error_prevention.py`, `scripts/image_compatibility_layer.py` | dead cStringIO shims deleted in Phase 5a (commit `3eeedd8`) |
| 1   | `pytest.ini` | dev tooling; travels with `tests/`, not part of the shipped runtime |

### Differing content (17) — legacy holds the modernized versions (correct)

Because `legacy/cde/` becomes root, these modernized versions win on promotion —
which is the entire point of the modernization.

```
.gitignore
index.theme
requirements.txt
scripts/ColorDialog.py
scripts/ColorFun.py
scripts/Drawer.py
scripts/GenDefaultDrawersAndLayout.py
scripts/Globals.py
scripts/MiscFun.py
scripts/MotifColors.py
scripts/Opts.py
scripts/PicButtonCommand.py
scripts/ThemeBackdrops.py
scripts/ThemeGtk.py
scripts/WorkspaceFuncs.py
scripts/XfceDecor.py
scripts/cdepanel.py
```

### Legacy-only (5) — added on promotion (intended)

```
README.md                      # consolidated single README (v1.5.2)
gtk-3.0/gtk.css                # theme-discovery fix (real dir replaces 0-byte file)
scripts/config_discovery.py    # Phase-4 extracted module
scripts/imaging.py             # Phase-4 extracted module
scripts/process_launch.py      # Phase-4 extracted module
```

## Top-level completeness

Every top-level runtime component the root tree needs is present in `legacy/cde/`:

```
scripts  backdrops  gtk-2.0  gtk-3.0  gtk-3.16  gtk-3.20  gtk-4.0  xfwm4
img  img2  icon_themes  palettes  index.theme  startpanel  install.py
cdepanel.spec  cdepanel.desktop  cdetheme.png  make_pyinstaller  make_pyinstaller_arm
requirements.txt
```

## Verdict

**Promotion is safe.** No runtime file is silently dropped; all the modernization
and fixes live in `legacy/cde/` and will ship. Every root-only file is dead code, a
dead variant, a consolidated doc, a bug-file being replaced, or dev-only tooling.

## Caveat (not a defect)

The shipped tarball will **not** contain `tests/`, `analysis/`, or `pytest.ini` —
they are deleted in step 2 and do not live under `legacy/cde/`. This is fine for
shipping, but it means the promoted/shipped tree has no test harness. To run the
suite against the promoted layout, keep the pre-promotion copy of `tests/`,
`analysis/`, and `pytest.ini`.
