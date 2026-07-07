# Security Findings — `cde` (CDE 1.5.2, X11 Linux desktop panel)

_Hardening pass, 2026-07-06. Adversarial audit + manual verification of every High finding against the cited code. `bandit`/`pip-audit` are not installed on this host — findings are from manual review; automated SAST would add taint-tracking and transitive-dependency CVE coverage._

> **Status (post-patch, re-scan confirmed 2026-07-06):** `security_remediation.patch` applied. **SEC-001, SEC-002 (gtk-launch branch), SEC-003, SEC-005, SEC-006 → RESOLVED** with no regression (independent re-scan verified). **Still open:** SEC-004, SEC-007, SEC-008, and the SEC-002 no-`gtk-launch` fallback — all the same `MiscFun` `shell=True` root cause, to be retired together under `/modernize-transform`. The re-scan also noted further unquoted `shell=True` sinks outside the 5-finding scope (`ColorDialog.py` palette-name `cp`/`rm` at :288/:303, `rm -rf {cache}/*` at :176; more `ColorFun.py` find/grep loops) — same class, same fix.

## Scorecard

| Severity | Count |
|---|---:|
| Critical | 0 |
| **High** | **1** |
| Medium | 3 |
| Low | 4 |
| **Total** | **8** |

_(7 in the initial scan + SEC-008 surfaced during patch review.)_

- **Dominant category:** CWE-78 OS Command Injection (6 of 8) — all trace to one design choice: the three `shell=True` exec wrappers in `MiscFun.py` (lines 24, 36, 51). Retiring those wrappers (argv `shell=False`) is the single highest-leverage fix.
- **Hardcoded credentials:** **none.** Confirmed by two independent scans. No `SECRETS.local.md` produced.
- **Adversarial verification dropped 7 candidate findings** (see below) — including one the earlier assessment had rated *High*.
- **No** insecure deserialization (`yaml.safe_load` is used), `pickle`/`eval`/`exec` on untrusted data, or instruction-shaped text aimed at manipulating automated analysis.

## Findings (severity-sorted)

| ID | CWE | Sev | Location | Exploit scenario | Fix |
|---|---|---|---|---|---|
| **SEC-001** | CWE-78 | **High** | `legacy/cde/scripts/WorkspaceFuncs.py:151-155` (`findPidAddToBlinkerList`, reached via `Run`→`QTimer`) | A third-party `.desktop` with a space-free payload `Exec=x;reboot$IFS-f` is loaded as a launcher; on click the extracted token is interpolated into `ps …uxa\|grep {command}` run with `shell=True`, executing `reboot`. | shlex-quote the `.desktop`-derived `command` before it enters the pipeline. |
| **SEC-002** | CWE-78 | Medium | `legacy/cde/scripts/WorkspaceFuncs.py:199,261` (`Run`/`RunDesktopEntry`) | A package installs a launcher literally named `evil;$(cmd).desktop`; `cmd='gtk-launch '+basename` runs via `shell=True`, executing the injected command. | shlex-quote the `.desktop` basename passed to `gtk-launch`. (The no-`gtk-launch` `cmd=command` fallback at :264 still shell-executes the Exec line — needs the argv refactor; see Remediation Log.) |
| **SEC-003** | CWE-78 | Medium | `legacy/cde/scripts/ColorFun.py:272-316` (`copyToCacheAndGenCdeIcon`) | A package ships an icon named `foo;$(touch /tmp/pwn).svg` with matching `Icon=`; during icon caching the basename becomes `{infile}`/`{outfile}`, interpolated unquoted into a `convert …` string run with `shell=True` — **code runs on panel render, no click required.** | shlex-quote `infile`/`outfile` before the `shell=True` convert pipeline. |
| **SEC-004** | CWE-78 | Low (latent) | `legacy/cde/scripts/MiscFun.py:24,36,51`; `Opts.py:40,47` | Root-cause `shell=True` helpers; today the interpolated paths are app-internal, but any future caller with attacker data inherits injection, and paths with spaces/metachars already break. | Convert helpers to argv lists with `shell=False`; replace `cp`/`ls` shell-outs with `shutil`/`glob`. **(Not patched — refactor; see log.)** |
| **SEC-005** | CWE-78 | Low | `legacy/cde/scripts/ColorDialog.py:169` | `subprocess.Popen(sys.argv[0], shell=True)` restarts through a shell; not attacker-controlled, but misbehaves if the install path has shell metachars/spaces. | Use the list form `subprocess.Popen([sys.argv[0]], shell=False)`. |
| **SEC-006** | CWE-1104 | Low | `legacy/cde/requirements.txt:18` (`Pillow>=8.0.0`) | The unbounded `>=` floor permits a locked/offline build to resolve a Pillow with image-parsing RCE CVEs; the panel feeds attacker-influenced icon/backdrop images to `PIL.Image.open`. | Floor at `Pillow>=10.3.0` (past the listed CVEs). |
| **SEC-007** | CWE-459 | Low | `legacy/cde/scripts/ColorFun.py:47` | `NamedTemporaryFile(delete=False)` leaves per-icon PNG temp files (disk fill; perms are safe `0600` so not cross-user disclosure). | `delete=True` with a context manager, or `os.unlink` in `finally`. **(Not patched — minor; see log.)** |

## Refuted / dropped candidates (adversarial verification)

7 candidates were dropped after trying to refute them:

1. **`ColorFun.py:550-644`** `find …` / `locate …|grep` `shell=True` — the juiciest-looking injection, but sits **after `return result[0]` at `ColorFun.py:502` — unreachable dead code.** *(The earlier assessment rated this High; the adversarial pass corrected it. Verified by reading the code.)*
2. **`scripts/switchtheme`** — Python-2 syntax (`print helptxt`); cannot run under Python 3, path inert.
3. **`ThemeBackdrops.py:73,147,178,184`** `shell=True` — interpolated `bgfile` is an app-internal `Globals.backdropdir` path, not attacker-controlled.
4. **`ColorFun.py:707`** `grep desktop {drawerdir}/*` — `drawerdir` is internal config. (Folded into SEC-004.)
5. **`DefaultApps.py` / `GenDefaultDrawersAndLayout.py`** subprocess calls — all list-form `shell=False` with fixed argv. Not vulnerable.
6. **`startpanel:42`** `xhost +si:localuser:"$USER"` — the scoped/safe form (local user only), not `xhost +`.
7. **`Opts.py:31`** — `yaml.safe_load`, and `PyYAML>=5.4.0` already includes the CVE-2020-14343 fix. Clean.

## Dependency CVEs

| Package | Constraint | Representative CVE allowed by range | Fixed version |
|---|---|---|---|
| Pillow | `>=8.0.0` (`requirements.txt:18`) | CVE-2022-22817 (`ImageMath.eval` code exec) | 9.0.0 |
| Pillow | `>=8.0.0` | CVE-2023-4863 (bundled libwebp heap overflow) | 10.0.1 |
| Pillow | `>=8.0.0` | CVE-2023-50447 (`ImageMath.eval` RCE) | 10.2.0 |
| Pillow | `>=8.0.0` | CVE-2024-28219 (buffer overflow in `_imagingcms`) | 10.3.0 |
| PyYAML | `>=5.4.0` | CVE-2020-14343 — **already fixed at floor**; code uses `safe_load` | 5.4 (satisfied) |
| PyQt5 / pyxdg / python-xlib / colors.py | `>=` floors | No specific high-severity CVE found in manual review; unbounded floors are a supply-chain-hygiene gap | pin exact versions / lockfile |

A default `pip install` today pulls a patched Pillow, but a reproducible/offline lock could resolve to a vulnerable 8.x/9.x — hence the floor bump.

## Remediation Log

| ID | Sev | Proposed fix | Patch file | Status |
|---|---|---|---|---|
| SEC-001 | High | `shlex.quote(command)` before the `ps\|grep` pipeline | `security_remediation.patch` | ✅ **RESOLVED** (applied + re-scan confirmed) |
| SEC-002 | Med | `shlex.quote(desktopentrybase)` at both `gtk-launch` sites | `security_remediation.patch` | ✅ **RESOLVED** for the `gtk-launch` branch; `cmd=command` fallback still open (→ SEC-004) |
| SEC-003 | Med | `shlex.quote(infile/outfile)` before the `convert` pipeline | `security_remediation.patch` | ✅ **RESOLVED** (applied + re-scan confirmed) |
| SEC-004 | Low | Convert `MiscFun` wrappers to `shell=False` argv | — | ⬜ Open — behavior-sensitive refactor; defer to `/modernize-transform` with equivalence tests |
| SEC-005 | Low | List-form `Popen([sys.argv[0]], shell=False)` | `security_remediation.patch` | ✅ **RESOLVED** (applied + re-scan confirmed) |
| SEC-006 | Low | `Pillow>=10.3.0` | `security_remediation.patch` | ✅ **RESOLVED** (applied + re-scan confirmed) |
| SEC-007 | Low | Temp-file cleanup (`delete=True`/`finally`) | — | ⬜ Open — minor; low priority |
| SEC-008 | Med | Quote/argv `cp {filename}` in `copyToCache` | — | ⬜ Open — same class; fold into SEC-004 refactor |

**Patch scope note:** the shareable patch fixes SEC-001 (High) plus SEC-002/003 (the reachable injection Mediums) and SEC-005/006, all via minimal, behavior-preserving edits (`shlex.quote` on the untrusted values, keeping the existing pipelines/env intact). SEC-004 and SEC-007 are deferred because a correct fix is a refactor, not a minimal diff — shipping a half-fix would risk breaking icon rendering / app launch. No `security_remediation.local.patch` exists (no credential findings).

## Patch Review

Independent adversarial review against the original code. **All hunks RESOLVES — no revision loop needed.** No credential values appear in the patch.

| Hunk / Finding | Verdict | Reason |
|---|---|---|
| `WorkspaceFuncs.py` `import shlex` | RESOLVES | Import present, enabling the quote calls. |
| SEC-001 findPidAddToBlinkerList | RESOLVES | `shlex.quote` single-quotes the value before the `grep {command}` shell interpolation; `;`, `$IFS`, `$()`, backticks all literal. Downstream `lines[-3]`/`words[1]` parsing untouched. |
| SEC-002 Run() gtk-launch | RESOLVES | `.desktop` basename single-quoted before the shell=True exec; filename metachars can't break out. |
| SEC-002 RunDesktopEntry gtk-launch | RESOLVES | Same fix, second site. |
| `ColorFun.py` `import shlex` | RESOLVES | Import present for the quote calls. |
| SEC-003 infile/outfile | RESOLVES | Both quoted and used ONLY inside the shell=True convert/`cp` templates (nothing opens/returns `outfile` directly); all other `{…}` vars are tmpdir-derived/constant. The real vector is `outfile` (from the untrusted basename) — quoted. |
| SEC-005 Popen self-restart | RESOLVES | `[sys.argv[0]]` + `shell=False` removes the shell; `sys.argv[0]` is the program's own path, no regression. |
| SEC-006 Pillow floor | RESOLVES | `>=10.3.0` excludes the vulnerable range (clears CVE-2024-28219 and earlier); a floor doesn't pin, but correctly excludes for CVE remediation. |

### Residual same-class sinks (NOT fixed by this patch)

The reviewer confirmed the patch fixes exactly the five cited sites and no more. The **same CWE-78 `shell=True` class remains** at these adjacent sinks reachable from attacker-influenced icon/desktop/config names — all covered by the **SEC-004 root-cause refactor** (convert the `MiscFun` wrappers to argv `shell=False`), which is why that refactor is the real long-term fix:

- `ColorFun.py:328` `copyToCache` — `cp {filename} {fullname}`, `filename` attacker-influenced, unquoted. **(SEC-008 below.)**
- `WorkspaceFuncs.py:202` / `:264` — the `cmd=command` fallback when `gtk-launch` is absent: `command` is `parts[-1]` from the `.desktop` `Exec=` line, so a system without `gtk-launch` still injects. (This is the "Partial" caveat on SEC-002.)
- `ColorDialog.py:159` / `:176` — `cp {configfile} {backup}` and `rm -rf {cache}/*` interpolate `Globals` path vars; low risk if those stay static, but unquoted.
- `ThemeBackdrops.py:73,82,147` — further `shell=True` sinks (internal `backdropdir` paths; lower risk).

**Added finding from patch review:**

| ID | CWE | Sev | Location | Note |
|---|---|---|---|---|
| SEC-008 | CWE-78 | Medium | `legacy/cde/scripts/ColorFun.py:328` (`copyToCache`) | `cp {filename} {fullname}` under shell=True with an attacker-influenceable icon `filename`; same class as SEC-003, surfaced during patch review. **Not patched** — fold into the SEC-004 argv refactor (or a follow-up `shlex.quote`). |

**Bottom line:** the shareable patch cleanly closes the High finding and the two reachable injection Mediums with no behavior risk. The remaining sinks (SEC-004, SEC-007, SEC-008, and the residuals above) are the same root cause and should be retired together by converting the three `MiscFun` exec wrappers to `shell=False` argv form under `/modernize-transform` with equivalence tests — a refactor, not a minimal diff.
