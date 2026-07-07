# Modernization Preflight — `cde`

_Environment readiness check for CDE 1.5.2 — a CDE/Motif desktop panel for **X11 (non-Wayland) Linux distros** (primary); Termux/Android-under-proot is a secondary tinkering target, not the primary one. Generated 2026-07-06 on Windows 11. Updated 2026-07-06 after staging source under `legacy/cde/` and installing the analysis toolset._

## Status table

| Check | Status | Found | Fix |
|---|---|---|---|
| 1 — Detect the stack | ✅ | Python 3 GUI app (~13.7k LOC, 46 `.py`; 38 files / 12.7k LOC under `scripts/`). PyQt5 + Pillow + python-xlib + PyYAML + pyxdg. Packaged with PyInstaller. Targets **X11 (non-Wayland) Linux desktops** (primary); Termux/Android-under-proot secondary. | — |
| 2 — Analysis tooling | ✅ | `scc` 3.7.0, `lizard` 1.23.0, `glow` 2.1.2, `delta` 0.19.2, `pylint` 4.0.4 all installed. `cloc` not installed — intentional, it's only the `scc` fallback. | — (resolved). |
| 3 — Build toolchain | ⚠️ | Python 3.14.3 present; **38/38 scripts syntax-compile clean**. But runtime deps (PyQt5/PIL/colors/xdg) **not installed in any of the 3 venvs**, and `python-xlib` is X11-only so the app **cannot run on this Windows host**. | Static analysis works; running/dual-execution does not. |
| 4 — Source completeness | ✅ | All local module imports resolve — no missing-include problem. Descriptors present (15 `.desktop`, config/layout, 131 `.dp` palettes, GTK rc/css). Source now staged under **`legacy/cde/`** (7.0 MB, 38 `.py`; venvs/`.git`/IDE/workflow dirs excluded). | — (resolved). |
| 5 — Optional context | ⚠️ | No APM/observability MCP; no runtime logs. Git history is **a single "Initial commit"** — no change-frequency signal for risk ranking. | Optional; degrades risk/timing annotations only. |

**Verdict: Ready-with-gaps** — but the gaps are now only the ones that can't be fixed on this host. Source is staged, and the analysis toolset (`scc`/`lizard`/`glow`/`delta`) is installed, so `assess`/`map`/`extract-rules`/`brief` are **Ready** with full-quality metrics. The remaining gaps: the X11 app can't be executed on Windows (so `transform`/`reimagine` equivalence falls back to golden-master fixtures), `harden` lacks a Python SAST scanner (`bandit`/`semgrep`), and git history is a single commit. None are blockers.

---

## Check 1 — Stack

| Aspect | Detected |
|---|---|
| Language | Python 3 — 46 `.py` files; **10,423 lines of code** (scc; 13,728 physical incl. comments/blanks). Core under `scripts/`. |
| Largest modules | `cdepanel.py` (1384 code), `DefaultApps.py` (762), `ColorFun.py` (508), `PicButtonCommand.py` (399), `Drawer.py` (388) |
| GUI framework | PyQt5 (imported in 19 files); Pillow/PIL imaging (4 files) |
| System integration | `python-xlib` (2 files, X11-only), `pyxdg`, `PyYAML` (via `Opts.py`) |
| Build / packaging | **PyInstaller** — `cdepanel.spec`, `make_pyinstaller`, `make_pyinstaller_arm`, plus `install.py`. **No `setup.py`, `pyproject.toml`, `setup.cfg`, or `Makefile`.** |
| Config descriptors | 15 `.desktop` (XDG) entries, `config`/`layout` files, 131 `.dp` palettes, GTK theme `rc`/`css` |
| Target platform | **X11 (non-Wayland) Linux distros** — primary. Termux/Android (Debian proot) is a secondary tinkering target and is poorly supported. CDE/Motif look-and-feel. |

## Check 2 — Analysis tooling (installed)

| Tool | Version | Used by |
|---|---|---|
| `scc` | 3.7.0 | `assess` — authoritative LOC (code vs comment/blank) + complexity |
| `lizard` | 1.23.0 | per-function cyclomatic complexity (CCN) |
| `glow` | 2.1.2 | rendering markdown artifacts |
| `delta` | 0.19.2 | `transform`/`reimagine` — side-by-side diffs |
| `pylint` | 4.0.4 | Python lint |

`cloc` is **not** installed, by design — it exists in the workflow only as the `scc` fallback, and `scc` is present. (Note: `pip install cloc` gets the wrong package — "Command Line Object Chaining", not the AlDanial line counter. The real one is `scoop install cloc` / `apt install cloc`. Not needed here.)

The assessment was regenerated with these tools: LOC/complexity in `ASSESSMENT.md` now come from `scc` + `lizard`, not the earlier `find`+`wc`/keyword-count fallbacks.

## Check 3 — Build toolchain

- **Interpreter:** Python 3.14.3 ✅
- **Syntax smoke test:** `py_compile` over all 38 `scripts/**/*.py` → **0 failures.** The tree parses clean on 3.14.
- **Runtime deps:** ❌ `PyQt5`, `Pillow`, `colors.py`, `pyxdg` are **not installed** in `venv/`, `.venv/`, or `.venv1/` (all three are empty 3.14.3 envs). System Python has only `Xlib` and `yaml`.
- **Platform mismatch:** the app is an X11 (non-Wayland) Linux desktop panel. `python-xlib` imports but does not function on Windows, so **the app cannot be executed on this host** regardless of pip installs.

Consequence: characterization/equivalence tests that need a running program can't dual-execute here. They must fall back to **recorded traces / golden-master fixtures** — which is normal for a platform-bound GUI app being analyzed off-target.

To at least enable import-level analysis on Windows:
```
py -m pip install PyQt5 Pillow colors.py pyxdg PyYAML
```
(python-xlib will install but stays non-functional off X11.)

## Check 4 — Source completeness

- **Missing includes:** none. Every local `import` resolves to a file in `scripts/`; only third-party modules (PyQt5, PIL, Xlib) are external, as expected.
- **Descriptors:** present and rich — `.desktop` launchers, `config`/`layout`/`preferredapps`, palette `.dp` files, GTK/xfwm theme resources. Good for entry-point and config mapping.
- **Binary-only artifacts:** none blocking. The PyInstaller `.spec` is source, not a black-box binary.
- **Structural gap — RESOLVED:** source is now staged under **`legacy/cde/`** (7.0 MB), so the `legacy/` glob convention resolves. The copy excludes the three venvs, `.git`, `.idea`, `.claude`, and the workflow dirs (`analysis`, `modernized`, `icon_themes`); it contains `scripts/` (38 `.py`), the GTK theme dirs, palettes, backdrops, install/packaging files and docs. Verified: no venv/VCS junk, 38 Python files present.

## Check 5 — Optional context

- No observability/APM MCP connected; no batch/runtime logs → no runtime overlay in `assess`, no timing annotations in `map`.
- Git history is a single commit → no change-frequency data to sharpen risk ranking.

---

## Per-command readiness

| Command | Verdict | Note |
|---|---|---|
| `assess` | ✅ Ready | Done — `ASSESSMENT.md` generated with real `scc`+`lizard` metrics against `legacy/cde/`. |
| `map` | ✅ Ready | Source + tools present. Caveat (not a blocker): thin git history + no telemetry mean no change-frequency risk ranking or timing annotations. |
| `extract-rules` | ✅ Ready | Clean logic mining — all imports resolve, no missing includes. |
| `brief` | ✅ Ready | Needs only the discovery artifacts (`assess` done; run `map`/`extract-rules` next); no tooling. |
| `transform` | ⚠️ Ready-with-gaps | `delta` now present. Remaining gap: no target stack passed, and the X11 app can't run on Windows → equivalence falls back to golden-master fixtures, not live dual-execution. |
| `reimagine` | ⚠️ Ready-with-gaps | Same run/target gaps as `transform`; `delta` gap now resolved. |
| `harden` | ⚠️ Ready-with-gaps | `pylint` present, but still **no SAST** (`bandit`/`semgrep`) or CVE scanner (`pip-audit`). `pip install bandit pip-audit`. (Security scan already run in `assess` found the injection cluster; SAST would add automated coverage.) |
| `uplift` | ➖ N/A | No same-stack version-bump target passed. (PyQt5→PyQt6 would qualify — see `ASSESSMENT.md`.) |

---

## Remaining items

**No blockers.** Source is staged, tooling is installed, and `assess` has run. What's left are non-blocking gaps that can't be closed on this Windows host:

1. **Can't run the app here** (X11-only) — before `transform`/`reimagine` can *prove* a refactor equivalent, capture golden-master fixtures (e.g. generated theme output) on a non-Wayland Linux (X11) host — the primary target. This is the one real prerequisite for the transform phase.
2. **`harden` SAST** (optional) — `pip install bandit pip-audit` to add automated scanning on top of the manual security pass already in `ASSESSMENT.md`.
3. **Thin git history** (can't fix) — only degrades change-frequency risk ranking in `map`.

Next step: `/modernize-map legacy/cde`, or act directly on the top finding — `ColorFun.findIconFromName1` (top security finding **and** a top-3 complexity hotspot).
