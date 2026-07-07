# Phase 2 Plan — Eliminate the `shell=True` command-injection class

**Status:** **DONE 2026-07-07 — Option A** (approved & executed). All `shell=True`
eliminated. Branch `phase2-shell-hardening`. See "Results" below.

## Results (2026-07-07)

- **36 call sites across 10 files** converted (33 wrapper sites + a 2nd,
  previously-uninventoried shell layer in `ThemeBackdrops.py`: `_run_cmd_logged`
  + 2 direct `subprocess.run(shell=True)` + 12 callers).
- `MiscFun` wrappers rewritten to argv `shell=False` (`run_capture`,
  `run_capture_oe`, `run_bg`); old names removed; a `_as_argv` guard rejects the
  old string contract.
- Groups: **A** fs-ops → `shutil`/`glob`/`pathlib` (also fixes the `rm -rf`
  empty-path hazard + D-9 `ls -v` crash); **B/C** single/multi commands → argv;
  **D** pipelines (`find`/`locate`/`grep`, `ps|grep`, 13-command `convert`) →
  `os.walk`/Python filtering / per-line `shlex.split` (no shell).
- **Gates green:** `grep shell=True` = 0 live; `py_compile` all modules OK;
  Phase-1 golden masters unchanged (18 passed / 2 xfailed); new security suite
  `tests/test_subprocess_hardening.py` (6 passed, 1 skipped) — incl. a proof that
  a `; rm -rf / $(whoami)` payload reaches the child as one literal argv element.
- **Not yet done (HITL / needs X11):** re-run `/modernize-harden` scan to
  formally close SEC-004/006/007/008; WSL/X11 smoke of the side-effect callers
  (`gtk-launch`/`xfconf`); commit is on the branch, **not pushed**.
**Command:** `/modernize-transform` (module: `MiscFun.py` + call sites)
**Generated:** 2026-07-07
**Prereq met:** Phase 1 golden masters exist (`color_derivation`, `theme_output`,
`layout_output`) — the equivalence oracle for this transform.

---

## 1. Objective & security payoff

Convert the three `shell=True` subprocess wrappers in `MiscFun.py` — and the
call sites that feed them — to argv-list `shell=False` execution (or, where the
command is really a filesystem op, to Python stdlib). This closes the **CWE-78
command-injection class**: the assessment's High finding (untrusted `.desktop`
`Icon=` interpolated into an unquoted shell) plus the Medium/Low `shell=True`
findings around it.

Today all three wrappers run a **string** through the shell:

```python
# MiscFun.py:24 / :36 / :51
subprocess.Popen(cmd, shell=True, ...)          # execWSysLibsNonBlckStdOE
subprocess.Popen(cmd, shell=True, ...)          # execWSysLibNonBlock
subprocess.check_output(cmd, shell=True, ...)   # execWSysLibsStdO
```

Any caller that interpolates a filesystem path (icon name, palette name, cache
dir) into that string is injectable (`Icon=x;reboot;`).

---

## 2. Scope — the call-site inventory (33 live sites, 9 files)

Mapped by grep. Grouped by the transform each needs:

| Group | Sites | Files (representative lines) | Target |
|---|---:|---|---|
| **A. Filesystem ops** (`cp`,`rm -rf`,`ls -v`,`touch`) | ~9 | cdepanel `680,1769,1270,1278`; ColorDialog `143,160,177`; Opts `41,48` | Python stdlib (`shutil`,`pathlib`,`os`) — **remove subprocess entirely** |
| **B. Single external command** (`gtk-launch`,`xdg-open`,`convert`,single `xfconf-query`) | ~8 | PicButtonCommand `203`; WorkspaceFuncs `211,272,279`; cdepanel `1881,1891`; ThemeGtk `263`; ThemeBackdrops `53` | `subprocess.run([...], shell=False)` |
| **C. Multi-command block** (6-line `xfconf-query` script) | 1 | XfceDecor `494` | Loop of argv `run([...])` calls |
| **D. Pipelines** (`locate\|grep`, `find`, `ps\|grep`) | ~10 | **ColorFun** `317,330,552,570,582,606,620,638,711` (icon search, **SEC-004 High**); WorkspaceFuncs `158` (blinker PID) | Python (`os.walk`/`glob`, `subprocess` pipe without shell, in-Python filtering) |

Concrete examples:
- **D / SEC-004 High** — `ColorFun.py:619`: `"""locate {basenameext}|grep icon|grep -i {e}"""` → shell pipeline with interpolated `basenameext`.
- **A / dangerous** — `ColorDialog.py:176`: `"""rm -rf {cache}/* """` → replace with a scoped "delete directory *contents*" in Python (also removes the empty-`cache` catastrophe risk).
- **A** — `cdepanel.py:679`: `'cp'+' '+layoutfile+' '+backup` → `shutil.copy`.

---

## 3. Key decision — how far does Phase 2 reach? (needs your call)

Group **D** (ColorFun's 9 icon-search pipelines) is where the **High** injection
lives — but the brief originally assigned ColorFun to **Phase 3** (alongside the
broken color picker + colour bugs D-1/D-2). The three wrappers are shared by
Groups A–D, so converting the wrapper API to argv **breaks the pipeline callers
unless they're converted too**. Two ways to resolve:

- **Option A (recommended) — Phase 2 eliminates *all* `shell=True`, ColorFun
  included.** One provable milestone: "no shell injection anywhere." Phase 3
  then shrinks to purely non-shell work (color-picker crash + D-1/D-2). Cleaner
  security seam; no half-converted wrapper API; the High finding dies now.
  *Cost:* Phase 2 grows to include ColorFun's icon-search rework (the CCN-32
  `findIconFromName1` hotspot) → size **M**, not S.

- **Option B — keep the brief's split.** Phase 2 converts Groups A/B/C and gives
  ColorFun's 9 sites a single *quarantined, clearly-labelled* legacy shell
  helper, removed in Phase 3. *Cost:* `shell=True` (and the High finding)
  survives in one documented spot until Phase 3; the wrapper API is dual-mode
  meanwhile. Size **S**.

My recommendation is **A** — the whole point of this phase is to kill the
injection class, and leaving the *High* site for later undercuts that.

---

## 4. Transform approach

1. **New subprocess helper** (rewrite `MiscFun`'s three wrappers; keep the names
   or introduce `proc.run/run_capture/popen` and re-point callers):
   - `run(argv, ...)` → `subprocess.run(argv, shell=False, ...)`, returns `CompletedProcess`.
   - `run_capture(argv)` → returns `stdout` str (replaces `execWSysLibsStdO`).
   - `popen(argv)` → `Popen` for fire-and-forget (gtk-launch/self-restart).
   - **Preserve the PyInstaller env fix** (`pip_env` stripping `LD_LIBRARY_PATH`,
     MiscFun:15-17) — this is load-bearing under PyInstaller (PANEL-43); carry it
     into every call.
   - All accept **lists**, never strings.
2. **Group A → stdlib:** `shutil.copy`/`copytree`, `pathlib.Path.touch`,
   `os.listdir` + natural sort (fixes D-9 `ls -v` fragility too), and a scoped
   "empty a directory" for the `rm -rf {cache}/*` case.
3. **Group B/C → argv:** tokens are already known; `shlex.split` only for the
   fixed literal command strings, never for interpolated user data.
4. **Group D → Python:** `find` → `glob`/`os.walk`; `locate|grep` and `ps|grep`
   → run the base command with `run_capture` (argv) and filter in Python. This
   is what actually neutralizes SEC-004.

---

## 5. Equivalence & validation strategy

- **Generated files (theme + layout):** Phase 1 golden masters (`theme_output`,
  `layout_output`) already lock these. Callers ThemeGtk:263 / ThemeBackdrops:53 /
  XfceDecor:494 write theme output; cdepanel layout `cp`/`ls`/`touch` feed layout
  gen → **the existing golden suite proves those outputs are byte-identical.**
- **New injection regression tests:** feed paths containing spaces / `;reboot;` /
  `$(...)` / quotes to the icon lookup (SEC-004), palette save (ColorDialog), and
  cache clear, and assert the metacharacters are passed **literally** (no shell
  execution, no word-splitting). These are the tests that prove the vuln is
  closed — they must **fail against the old code and pass against the new**.
- **Filesystem-op unit tests:** copy/rm/list/touch against a temp tree, incl. the
  edge cases (`rm -rf` on an empty/space cache path must not escape scope).
- **Side-effect callers (can't golden-master on Windows):** `gtk-launch`,
  `xdg-open`, `xfconf-query` cause external effects (launch app / set DE state),
  not file output. These get **argv-shape assertions** (we assert the exact argv
  list built) + **manual smoke on WSL/X11** for a representative few.
- **Full Phase-1 suite must stay green** (18 passed / 2 xfailed) throughout.

---

## 6. Step sequence (within the phase)

1. Write the injection regression tests **first** (red against current code) —
   proves we have a failing oracle for the vuln.
2. Introduce the new argv helper; keep old wrappers temporarily.
3. Migrate Group A (fs ops) → stdlib. Run Phase-1 + fs tests.
4. Migrate Group B/C (single/multi external) → argv. Run theme/layout goldens.
5. Migrate Group D (pipelines incl. ColorFun) → Python. Run injection tests.
6. Delete the old `shell=True` wrappers; grep confirms zero `shell=True` remain.
7. Re-run `/modernize-harden` scan to confirm SEC-004/006/007/008 resolved.

---

## 7. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Missed call site leaves a live `shell=True` | Grep inventory (33 sites, §2); final `grep -rn 'shell=True'` gate = 0 |
| `shutil`/`rmtree` semantics differ from `cp -r`/`rm -rf` (symlinks, empty glob) | Unit tests per op incl. the empty-cache edge; preserve `copytree(symlinks=True)` where the app relied on it |
| Pipeline rewrite changes results (grep `-i`, ordering) | Characterization tests on ColorFun icon-search against a fixture icon tree before/after |
| Side-effect callers can't be golden-mastered on this host | argv-shape assertions + WSL/X11 manual smoke; explicitly logged as not-file-verified |
| ColorFun rework overlaps Phase 3 (if Option A) | Accept the merge; Phase 3 shrinks to picker + D-1/D-2 (re-scope the brief) |

---

## 8. Entry / Exit criteria

**Entry (all met or pending your approval):**
- [x] Phase 1 golden masters exist and pass.
- [x] Call-site inventory complete (§2).
- [ ] **This plan approved** + Option A/B chosen.

**Exit:**
- Zero `shell=True` in scope (Option A: whole codebase; Option B: except the one
  quarantined ColorFun helper).
- Injection regression tests pass (and demonstrably failed pre-change).
- Phase-1 theme + layout golden masters byte-identical.
- `/modernize-harden` re-scan shows SEC-004/006/007/008 resolved.
- No behavior change to generated files; side-effect callers smoke-tested on X11.

## 9. Rollback

Work on a branch; `legacy/cde/` is under git. Each group (A→D) is a separate
commit so any single group can be reverted independently if a golden master or
smoke test regresses.

## 10. Approval Block

```
Approved by: ________________  Date: __________
Approval covers:  Phase 2  (option:  A = all shell=True  |  B = brief split)
```
