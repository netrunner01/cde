# Modernization Brief — `cde` (CDE 1.5.2, X11 Linux desktop panel)

**Status:** **Phase 1 APPROVED** 2026-07-07 (Phase 1 only; D-1 & D-2 decided = **FIX**). Phases 2–6 not yet approved. See §8.
**Generated:** 2026-07-07
**Recommended pattern:** Refactor in place (from `ASSESSMENT.md`)
**Target stack:** *recommended below* — Python 3.12+ / **PyQt5** (stay), PEP 621 packaging (no cross-stack rewrite). PyQt6 uplift is **parked** (Phase 6, deferred — may or may not revisit).

**Built from these inputs (mtimes so reviewers can see the basis):**

| Input | Source command | Mtime |
|---|---|---|
| `ASSESSMENT.md` | `/modernize-assess` | 2026-07-06 16:30 |
| `topology.json` + `*.mmd` | `/modernize-map` | 2026-07-06 17:23 |
| `BUSINESS_RULES.md` + `DATA_OBJECTS.md` | `/modernize-extract-rules` | 2026-07-07 |
| `SECURITY_FINDINGS.md` + patch | `/modernize-harden` | 2026-07-06 (applied & re-scanned) |

---

## 1. Objective

`cde` is a ~10,400-line Python 3 / PyQt5 desktop panel that recreates the CDE/Motif front panel and generates matching GTK2/3/4, Xfce, LXQt, and Openbox themes for **X11 (non-Wayland) Linux** desktops. It works, and its 8-domain structure is sound — but it carries **PyQt4-era code that already crashes under PyQt5** (the color picker `AttributeError`s on open), a **`shell=True` command-injection cluster** rooted in three wrapper functions, **zero automated tests**, and no real packaging. The objective is to move it **from** a fragile, untested, injection-prone PyQt5 codebase **to** a secure, tested, PEP 621-packaged Python 3.12+/PyQt6 application **without changing what it does or rearchitecting it** — a targeted, provable in-place refactor of a handful of high-risk modules, proven correct against golden-master fixtures. Why now: the injection cluster and the broken color picker are live defects, and the codebase is small enough that the cleanup is cheap and low-risk while it stays understood.

**Target-stack recommendation (for approval — §7):** stay on the same stack and modernize it in place. Committed end state = **Python 3.12+**, **PyQt5** (retained), **argv/`shell=False` subprocess** throughout, **pinned dependencies** via a `pyproject.toml` (PEP 621) replacing the `>=`-only `requirements.txt`, and a **golden-master test suite**. The **PyQt6 uplift is parked** (Phase 6 below) — the assessment lists it as optional; the user has deferred it and may or may not revisit. No new language, framework, or service topology — the assessment explicitly recommends against Rearchitect/Rebuild.

---

## 2. Target Architecture

The end state is a **single packaged desktop application**, not a service mesh — so the C4 "containers" below are the installable package, its test/fixture assets, and the on-disk data stores the panel reads/writes. The domain boundaries are **preserved from today**; what changes is packaging, the god-object decomposition, security of the subprocess layer, and the Qt version.

```mermaid
C4Container
    title End-state container view — cde (packaged PyQt5 desktop app; PyQt6 parked)

    Person(user, "Desktop user", "Runs the panel, launches apps, tweaks the palette")
    Person(installer, "Installer / tinkerer", "Sets up the panel on a fresh X11 Linux host")

    System_Boundary(cde, "cde (pip-installable package, pyproject.toml)") {
        Container(shell, "panel_shell", "Python/PyQt5", "Entry point + CdePanel widget (decomposed): config discovery, orchestration, shutdown")
        Container(widgets, "widgets", "Python/PyQt5", "Launcher buttons, drawers, VBox sub-panels, sprite maps")
        Container(wm, "wm", "Python + python-xlib/ewmh", "EWMH/Xlib workspace & window control")
        Container(config, "config", "Python + PyYAML/pyxdg", "Options, default/preferred-app resolution, drawer & layout generation")
        Container(theming, "theming", "Python + Pillow", "Per-DE theme generation: GTK2/3/4, xfwm4/openbox decor, backdrops")
        Container(color, "color", "Python", "Motif colorset derivation, .dp palette parsing, palette editor")
        Container(imaging, "imaging", "Python + Pillow", "Icon cache, XPM recolor, xdg icon resolution")
        Container(core, "core / subprocess", "Python (stdlib)", "Shared state, argv/shell=False process + fs helpers, platform detection")
        Container(tests, "tests + golden masters", "pytest", "Characterization / property / contract tests + recorded-output fixtures")
    }

    ContainerDb(cfg, "config / layout / drawers", "files (~/.config/CdePanel)", "Panel config, panel layout, per-drawer app lists")
    ContainerDb(pal, "palettes", "*.dp files", "8-color Motif base palettes")
    ContainerDb(cache, "icon-cache", "files", "Colorized icon cache")
    ContainerDb(themeout, "theme-output", "gtk/xfwm/openbox files + backdrops", "Generated theme assets")
    System_Ext(sys, "Desktop environment", "Xfce/LXQt/Openbox/GNOME, xfconf, gtk-launch, ImageMagick")

    Rel(user, shell, "Uses")
    Rel(installer, config, "Installs / generates")
    Rel(shell, widgets, "Builds")
    Rel(shell, color, "Opens editor")
    Rel(shell, theming, "Triggers regen")
    Rel(widgets, wm, "Switches workspace / launches")
    Rel(config, pal, "Reads")
    Rel(color, pal, "Reads/writes")
    Rel(theming, themeout, "Writes")
    Rel(imaging, cache, "Writes")
    Rel(shell, cfg, "Reads/writes")
    Rel(core, sys, "Shells out (argv)")
    Rel(theming, sys, "xfconf / convert")
```

**Legacy component → target component**

| Legacy (today) | Target (end state) | Change |
|---|---|---|
| `cdepanel.py` (2,013 LOC god object) | `panel_shell` pkg: `CdePanel` + extracted `config_discovery`, `icon_cache`, `process_launch` | **Decompose**; break `Globals↔ColorFun` cycle |
| `PicButton*.py`, `Drawer.py`, `VBox.py`, `SpritesResourcex.py` | `widgets` pkg | Move as-is; dedupe `Sprites*` variants |
| `WorkspaceFuncs.py`, `ewmh/` | `wm` pkg | Move as-is |
| `Opts.py`, `DefaultApps.py`, `GenDefaultDrawersAndLayout.py` | `config` pkg | Move; centralize duplicated XDG dir lists |
| `ColorFun.py` (+ orphan shims) | `imaging` pkg | Fix icon-shell injection; **delete** `cstringio_error_prevention.py`, `image_compatibility_layer.py` |
| `ColorDialog.py`, `MotifColors.py`, `HelpDialog.py`, `ui_*.py` | `color` pkg | Fix broken PyQt4 signal/slot; decide D-1/D-2 (`.ui` regen deferred with the parked PyQt6 uplift) |
| `Theme*.py`, `XfceDecor.py`, `OpenboxTheme.py`, `Sprites*` | `theming` pkg | Move; fix D-5; unify duplicated `process.py` |
| `Globals.py`, `MiscFun.py`, `platform_utils.py` | `core` pkg | **`MiscFun` shell=True → argv**; `cp`/`rm` → `shutil` |
| `install.py`, `startpanel`, `switchtheme` | packaging: `pyproject.toml` console-scripts + thin launchers | Pin deps; PEP 621 |
| *(none)* | `tests/` + golden-master fixtures | **New** |

---

## 3. Phased Sequence

Ordered **strangler-fig / leaf-first**: the test foundation enables everything; then the lowest-coupling, highest-security-value core (`MiscFun`) before the modules that depend on it; the god-object decomposition after its dependencies are stable; hygiene and the Qt6 uplift last. T-shirt sizes are **relative shares of the COCOMO index (~39)** — a ranking of phases against each other, **not durations**. No time or cost figures are implied.

### Phase 1 — Test Foundation & Golden Masters *(prerequisite; captured via test-engineer characterization, not a `/modernize-*` transform)*
- **Scope:** Stand up pytest; capture golden-master fixtures on an **X11 Linux host** for the 4 persona flows — colorset derivation (`colorshash` output for the stock palettes), generated theme files (GTK2/3/4 `cdecolors.*`, xfwm4 `themerc`, openbox `themerc`, backdrops), and default drawer/layout generation.
- **Entry:** X11 Linux host available; stock palettes + a representative `.desktop` corpus selected.
- **Exit:** Deterministic fixtures committed; a re-run of legacy code reproduces them byte-for-byte (or via documented normalization); coverage spans every P0 rule in §5.
- **Scale:** S · **Risk:** Medium — *(1)* the app can't run on the Windows dev host (X11-only) → **mitigate:** provision an X11 Linux VM/container as the fixture-capture environment; *(2)* generated output may embed non-determinism (paths, ImageMagick version) → **mitigate:** normalize/pin in the fixture harness.

### Phase 2 — Security core: `MiscFun.py` `shell=True` → argv *(`/modernize-transform`)*
- **Scope:** Convert the three `execWSysLib*` wrappers to argv-list `subprocess.run(shell=False)`; replace `cp`/`rm`/`ls` shell-outs with `shutil`; update **all** call sites (`cdepanel.py:679,1269,1275,1767`, `ThemeBackdrops.py`, etc.). Closes CWE-78 **SEC-004/007/008**.
- **Entry:** Phase 1 golden masters green for every flow that touches these wrappers.
- **Exit:** No `shell=True` in `MiscFun`; injection regression tests pass (metachar/space paths); all theme/layout golden masters **byte-identical**.
- **Scale:** S · **Risk:** Medium — *(1)* wide call-site fan-out, easy to miss one → **mitigate:** grep-driven call-site inventory + fixture diff on each; *(2)* argv quoting subtly changes what reaches `convert` → **mitigate:** golden-master byte diff on generated assets.

### Phase 3 — Color/icon sinks + broken color picker: `ColorFun.py`, `ColorDialog.py` *(`/modernize-transform`)*
- **Scope:** Fix the icon-shell injection in `findIconFromName1` (`ColorFun.py:618`, argv); fix the dead PyQt4 `SIGNAL`/`connect`/`emit` that crashes the picker (`ColorDialog.py:30,34`); fix the `rm -rf {cache}/*` `.format`+`shell=True`; **resolve defects D-1…D-4** (preserve-or-fix, per SME decision in §7).
- **Entry:** Phase 2 done; COLOR-1…12 golden masters captured; D-1/D-2 decisions ticked.
- **Exit:** Color picker opens without error; icon lookup uses argv; `colorshash` matches golden master (or the deliberately-corrected master if D-1/D-2 are "fix"); injection tests pass.
- **Scale:** M · **Risk:** High — *(1)* **D-1/D-2 fixes change rendered colors** for dark and Black/White palettes → **mitigate:** gate on an explicit SME golden-master decision, keep before/after fixtures; *(2)* the picker is currently untestable (crashes) → **mitigate:** characterize via the `mouseReleaseEvent` path that already works, add a smoke test that the dialog constructs.

### Phase 4 — Decompose the `cdepanel.py` god object *(`/modernize-transform`)*
- **Scope:** Extract config discovery, icon-cache, and process-launch out of `CdePanel` (~1,590 LOC / 91 methods) into `core`/`imaging` helpers; break both import cycles (`Globals↔ColorFun`, `COLOR↔THEME`).
- **Entry:** Phases 2–3 done (the extracted subprocess/color code is already secured & tested).
- **Exit:** `cdepanel.py` ≲ 800 LOC; no import cycles (verified by import-order-independent load); all 4 flows pass golden master; panel starts on X11.
- **Scale:** L · **Risk:** Medium — *(1)* highest coupling surface, load-order-sensitive cycles → **mitigate:** extract one responsibility at a time, fixture-diff after each; *(2)* silent `except: pass` (21 sites) can hide regressions → **mitigate:** narrow exceptions + log as part of the move.

### Phase 5 — Dead code, dependency & packaging hygiene *(`/modernize-transform` — cleanup)*
- **Scope:** Delete the two orphaned cStringIO shims (351 LOC); collapse duplicated `Sprites*` / `process.py` / XDG dir lists to one canonical copy each; pin `Pillow` and all deps; add `pyproject.toml` (PEP 621) with console-scripts; keep `startpanel`/`switchtheme` as thin wrappers.
- **Entry:** Independent of 2–4 for the dead-code/packaging parts (can branch right after Phase 1); do the Sprites/process dedupe after Phase 4 to avoid churn.
- **Exit:** No unimported modules; single canonical asset copies; `pip install .` works; deps pinned; no behavior change (golden masters unchanged).
- **Scale:** S · **Risk:** Low — main risk is deleting a "dead" file that's secretly imported → **mitigate:** grep-verify zero importers before each delete.

### Phase 6 — PyQt5 → PyQt6 uplift *(`/modernize-uplift`)* — **PARKED (deferred; may or may not revisit)**
> Not part of the approved active sequence. Documented here so it can be picked up later without re-planning. It has **no downstream dependents**, so parking it costs nothing — Phases 1–5 deliver a complete, tested, secured, packaged PyQt5 app on their own.
- **Scope:** `exec_`→`exec` (17 sites), drop `QString`/`UnicodeUTF8` pyuic4 shims, regenerate `.ui` with pyuic6, resolve any Qt6 enum/API relocations.
- **Entry (if revisited):** Phases 1–5 done — a stable, tested, secured, packaged PyQt5 base.
- **Exit:** Runs on PyQt6; zero `from PyQt5` imports; all golden masters pass; picker + panel smoke tests green on X11.
- **Scale:** M · **Risk:** Medium — *(1)* Qt6 enum scoping / signal API diffs → **mitigate:** lean on the now-existing test suite + Qt's `pyqt5-to-pyqt6` guidance; *(2)* `.ui` regen may shift widget defaults → **mitigate:** golden-master the dialog layout.

```mermaid
flowchart LR
    P1["Phase 1<br/>Test Foundation<br/>& Golden Masters · S"]
    P2["Phase 2<br/>MiscFun shell→argv<br/>(SEC-004/7/8) · S"]
    P3["Phase 3<br/>Color/icon sinks +<br/>picker (D-1..D-4) · M"]
    P4["Phase 4<br/>Decompose<br/>cdepanel.py · L"]
    P5["Phase 5<br/>Dead code +<br/>packaging · S"]
    P6["Phase 6 · PARKED<br/>PyQt5 → PyQt6<br/>uplift · M"]

    P1 --> P2 --> P3 --> P4
    P1 --> P5
    P4 -. deferred .-> P6
    P5 -. deferred .-> P6
```

---

## 4. Business Walkthroughs

The four persona flows from `topology.json`, in business language, with the phase that touches each. (This app has no monetary/regulatory flows — "business" here means user-facing desktop behavior.)

| Persona | What happens (business language) | Legacy modules today | Replaced/touched by |
|---|---|---|---|
| **Desktop user** | Clicks a launcher on the CDE panel → the right app starts with a Motif-colorized icon | `startpanel`, `cdepanel`, `PicButtonCommand`, `DefaultApps`, `ColorFun` (icon), `WorkspaceFuncs` (spawn) | Icon shell-sink → **Phase 3**; spawn path & god-object → **Phase 4**; secured subprocess → **Phase 2** |
| **Desktop user / tinkerer** | Opens the palette editor, tweaks a palette → GTK + window-manager themes regenerate to match | `cdepanel`, `ColorDialog`, `MotifColors`, `Theme`, `ThemeXfce` (+ `palettes`, `gtk/wm theme output`) | Broken picker + color math (D-1/D-2/D-3) → **Phase 3**; theme-file defect D-5 → **Phase 3/5**; Qt6 dialog → **Phase 6 (parked)** |
| **Desktop user** | Switches virtual desktops / raises windows via the panel's workspace controls | `PicButtonToggle`, `cdepanel`, `WorkspaceFuncs`, `ewmh` | God-object decouple → **Phase 4**; otherwise stable (no rewrite) |
| **Installer / tinkerer** | Sets up the panel on a fresh X11 host and generates the CDE theme files | `install`, `GenDefaultDrawersAndLayout`, `switchtheme`, `Theme` (+ `layout`, `drawers`, `gtk theme output`) | Packaging/deps/install → **Phase 5**; secured shell-outs in install path → **Phase 2**; drawer-cap D-6 → **Phase 5** |

*All four flows are already SME-plausible (single-user desktop behavior), but the exact palettes and `.desktop` corpus used for golden masters need confirmation — see §7.*

---

## 5. Behavior Contract (P0 rules → regression suite)

These P0 rules **must be proven equivalent** (against golden masters) before the phase that touches them ships. Confidence drives whether SME confirmation is a blocker.

**Color derivation — Confidence: High (hand-verified against `MotifColors.py`).** Ship-blocking for **Phase 3**.
- **COLOR-1** brightness formula · **COLOR-2** dark/light/medium thresholds · **COLOR-3** black/white foreground · **COLOR-4/5/6** shadow/select derivation (dark/light/medium) · **COLOR-7** 48-bit normalize + grey fallback · **COLOR-10** 16→8bpp truncation · **COLOR-11** 4-color collapse to set 2 · **COLOR-12** 8-line palette format.
- ⚠️ **COLOR-4 embeds defect D-1** and **COLOR-7 embeds D-2** — these are *correct descriptions of buggy behavior*. The regression suite must assert the **decided** behavior (preserve or fix), not blindly the legacy output. **Blocker: D-1/D-2 decision (§7) before Phase 3.**

**Theme generation — Confidence: Medium (cited but not independently re-judged).** Ship-blocking for their phases; **citations must be re-confirmed first (blocker).**
- **THEME-1/2/3** GTK2/3/4 color-file mapping · **THEME-6** libadwaita/GNOME role mapping · **THEME-7/8** xfwm4 decor geometry + active/inactive colorsets · **THEME-10** themerc colors + centered title · **THEME-12** per-workspace colorized backdrops · **THEME-17/18** fixed LXQt/Openbox constants + openbox themerc · **THEME-24** theme skeleton + `cdetheme1` symlink.

**Panel / apps / install — Confidence: Medium (cited but not independently re-judged).** Ship-blocking for their phases; **citations must be re-confirmed first (blocker).**
- **PANEL-2/3** default-app resolution cascade + `.desktop` validity gate · **PANEL-10/11** layout self-heal + per-category catalog · **PANEL-16/17** fixed default layout + layout-line parsing · **PANEL-25** fill-missing-config defaults · **PANEL-39/40** fixed config dir + require-config-or-abort · **PANEL-48/50** verify-source-before-install + fixed install targets.

> **Confidence policy applied:** per the brief's rule, every P0 tagged below High is flagged as a blocker requiring SME/citation confirmation before its phase starts. Only the COLOR P0s clear that bar today (hand-verified); THEME-\* and PANEL-\* need a citation re-confirmation pass (cheap — re-read the cited lines) as each phase's first task.

---

## 6. Validation Strategy

No live dual-execution is possible on the Windows dev host (X11-only), so **golden-master / recorded-trace is the backbone**, supplemented per phase:

| Phase | Primary validation | Why |
|---|---|---|
| 1 | **Characterization + golden-master capture** | Establishes the oracle; nothing else can be proven without it |
| 2 | Golden-master **byte diff** on generated assets + **injection regression** (adversarial paths) | Refactor must be output-identical; new tests prove the vuln is closed |
| 3 | **Property-based tests** on the color math (COLOR-1…12 over random RGB) + golden master on `colorshash` + dialog smoke test | Math is pure & total → property tests catch clamp/overflow (COLOR-9) edges; before/after masters gate D-1/D-2 |
| 4 | Golden master on all 4 flows + **import-order-independence** check | Decomposition must not change behavior or reintroduce cycles |
| 5 | Golden master unchanged + `pip install .` smoke + zero-importer grep | Hygiene must be behavior-neutral |
| 6 *(parked)* | Golden master on PyQt6 + **manual UAT on X11** (picker, panel, drawers) | Deferred — applies only if the PyQt6 uplift is revisited |

**Contract tests** additionally pin the *format* of generated theme files (GTK `cdecolors.css`, xfwm `themerc`) so a mapping change (THEME-1/2/3/10) is caught even if colors coincidentally match.

---

## 7. Open Questions (tick before Phase 1 / the noted phase starts)

- [ ] **Target stack approved?** Python 3.12+/**PyQt5** (retained), PEP 621 packaging, in-place refactor (no cross-stack rewrite) — as recommended. PyQt6 uplift parked. *(Gates the whole plan.)*
- [ ] **X11 Linux host** available for golden-master capture and UAT? (The app cannot run on the Windows dev host.) *(Gates Phase 1.)*
- [x] **D-1 (dark-bg bottom-shadow green channel from red, `MotifColors.py:153`): FIX** (decided 2026-07-07). `bs_color[1]` must derive from `bg_color[1]` (green). Phase 3 golden master asserts the *corrected* output for dark palettes; the Phase 1 legacy baseline records the pre-fix value flagged "expected to change in Phase 3."
- [x] **D-2 (X11 color names → grey): FIX** (decided 2026-07-07). Add name→RGB resolution so `Black`/`White` (and `Black.dp`/`BlackWhite.dp`) resolve to their real colors instead of `#8888…`. Phase 1 records the legacy grey baseline flagged "expected to change in Phase 3."
- [ ] **THEME-17 divergence:** LXQt/Openbox themes ignore the user's palette and use fixed CDE constants — intended, or should they honor the palette? *(Gates the theming phase's contract.)*
- [ ] **Golden-master corpus:** which stock palettes and which `.desktop` set define "correct" output? *(Gates Phase 1.)*
- [ ] **Confidence re-confirmation:** accept a cheap citation re-read of THEME-\*/PANEL-\* P0s as each phase's first task (vs a full independent re-extraction)? *(Gates Phases 2–5 P0 sign-off.)*
- [x] **PyQt6 now or later?** **Parked** by the user (2026-07-07) — may or may not revisit. Phase 6 is deferred; it has no downstream dependents, so Phases 1–5 stand alone.

---

## 8. Approval Block

```
Approved by: tekguru@tekguru.us (Arthur Clark), via session   Date: 2026-07-07
Approval covers:   Phase 1 only
Decisions recorded:   D-1 = FIX,  D-2 = FIX
Phases 2–6:   NOT approved — require separate approval before execution.
```

> **Scope guard:** this approval authorizes **Phase 1 (test foundation & golden-master capture) only**. It does not authorize modifying `legacy/cde/` source — that begins at Phase 2. Phase 1 writes tests/fixtures/harness code and *reads* legacy code to characterize it; nothing more.
