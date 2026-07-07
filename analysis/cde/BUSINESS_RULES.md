# CDE 1.5.2 — Business Rules

**System:** `cde` (CDE/Motif-style desktop panel + theme generator for X11 Linux)
**Source:** `legacy/cde/`
**Generated:** 2026-07-07 (via `/modernize-extract-rules`, direct-subagent fallback — the Workflow path no-ops in this environment)
**Scope:** domain logic, calculations, validations, policies, and default/mapping rules mined from the Python source. UI/Qt-widget boilerplate is excluded.

> **What "business rules" mean for this app.** `cde` has little classic business logic; its domain is **CDE/Motif color theory** (deriving a full colorset from one base color), **theme-format generation** (translating those colors into GTK/Xfce/LXQt/Openbox theme files), and **panel/app-resolution policy** (how the front panel is laid out and how default apps are found). These are the rules a modernized rewrite must preserve to remain behavior-equivalent.

## Verification status

- **Color-derivation math (COLOR-1…12, the P0 crown jewels): directly verified** against `scripts/MotifColors.py` by the calling session — formulas, thresholds, the 4-color collapse, the grey fallback, and the two flagged bugs (dark-bg green-channel index, XPM line-terminator) all confirmed line-for-line.
- **Theme (THEME-*) and Panel (PANEL-*) rules:** extracted with specific verified citations by lens-scoped agents; spot-trusted, not independently re-judged. The extractors demonstrably read carefully (they caught real index-level bugs), so confidence is high, but citations should be re-confirmed before any rule is used as a golden-master assertion.
- A formal P0 judge panel was **skipped by design** — low marginal value for a theming app once the core math was hand-verified.

## Priority legend

- **P0** — core domain math, or a validation whose violation corrupts output / breaks the panel or install. Must be preserved or consciously changed.
- **P1** — important behavior a user would notice if lost.
- **P2** — minor / cosmetic.

## P0 index (preserve-or-decide)

| ID | Rule |
|----|------|
| COLOR-1 | Motif perceptual brightness formula |
| COLOR-2 | Dark / light / medium background classification thresholds |
| COLOR-3 | Black-or-white foreground pick by brightness |
| COLOR-4/5/6 | Shadow/select derivation for dark / light / medium backgrounds |
| COLOR-7 | Normalize color to 48-bit hex (grey fallback) |
| COLOR-10 | Reduce 16bpp → 8bpp by high-byte truncation |
| COLOR-11 | 4-color mode collapses sets 5–8 to set 2 |
| COLOR-12 | Palette = 8 lines, one base color each |
| THEME-1/2/3 | Map palette into GTK2 / GTK3 / GTK4 theme files |
| THEME-6 | Map CDE colorsets into libadwaita/GNOME color roles |
| THEME-7/8 | XFWM4 decoration geometry + active/inactive colorset mapping |
| THEME-10 | XFWM4 themerc colors + centered title |
| THEME-12 | Per-workspace backdrops colorized to each workspace's colorset |
| THEME-17/18 | Fixed CDE constants for LXQt/Openbox; Openbox themerc |
| THEME-24 | Install theme skeleton + `cdetheme1` symlink on first run |
| PANEL-2/3 | 6-level default-app resolution cascade + `.desktop` validity gate |
| PANEL-10/11 | Layout self-heal via DefaultApps; per-category catalog build |
| PANEL-16/17 | Fixed default front-panel layout + layout-line parsing |
| PANEL-25 | Fill missing config options from hardcoded defaults |
| PANEL-39/40 | Fixed config dir `~/.config/CdePanel`; require config or abort |
| PANEL-48/50 | Verify source files before install; fixed install target layout |

---

# Domain 1 — Color & palette (CDE/Motif color derivation)

Source: `scripts/MotifColors.py`, `scripts/ColorDialog.py`. **The canonical color model** is 8 "colorsets," each with 5 colors: `bg` (base), `fg` (text), `ts` (top-shadow / highlight), `bs` (bottom-shadow / shadow), `sel` (select). Only the `bg` of each set is read from the palette file; `fg/ts/bs/sel` are *derived*.

### COLOR-1 — Compute Motif perceptual brightness · **P0** · calculation
Given an RGB color with 16-bit channels (0–65535), brightness = `(intensity*75 + light*0 + luminosity*25) / 100`, where `intensity=(r+g+b)/3`, `luminosity=int(0.30r+0.59g+0.11b)`, `light=(min+max)/2`.
`MotifColors.py:103-125` · **VERIFIED.** Weights are NTSC luma. Because `XmLIGHT_FACTOR=0` (line 40) the `light` term is dead → effectively `0.75*intensity + 0.25*luminosity`. `luminosity` truncated to int; brightness is float.

### COLOR-2 — Classify background dark/light/medium · **P0** · mapping
Given base brightness B: `B < 13107` → DARK; `B > 60947.55` → LIGHT; else MEDIUM.
`MotifColors.py:279-284` · **VERIFIED.** Thresholds are percent-of-full-scale: dark ≤20%, light ≥93% (`XmCOLOR_PERCENTILE = 65535/100`).

### COLOR-3 — Pick black or white foreground · **P0** · calculation
Given base brightness B: `B > 45874.5` → fg black (0,0,0), else fg white (65535³).
`MotifColors.py:133-140,176-183,219-226` · **VERIFIED.** Threshold 70%. Same rule in all three derivations.

### COLOR-4 — Derive shadows/select, DARK background · **P0** · calculation
Each channel lightened toward white: `c += FACTOR*(65535-c)/100`, factors SEL=15, BS=30, TS=50.
`MotifColors.py:127-168` · **VERIFIED.** On dark bg all derived colors move up toward white. No clamping/rounding (floats). **Contains BUG D-1** (bottom-shadow green channel derived from red — see Defects).

### COLOR-5 — Derive shadows/select, LIGHT background · **P0** · calculation
Each channel darkened: `c -= c*FACTOR/100`, factors SEL=15, BS=40, TS=20.
`MotifColors.py:170-211` · **VERIFIED.** All derived colors darker than bg; BS(40%) darker than TS(20%) → sunken/raised bevel.

### COLOR-6 — Derive shadows/select, MEDIUM background · **P0** · calculation
Per-property factor interpolated by brightness `f = LO + B*(HI-LO)/65535`; SEL & BS darken (`c -= c*f/100`), TS lightens (`c += f*(65535-c)/100`). SEL LO=HI=15; BS LO=60,HI=40; TS LO=50,HI=60.
`MotifColors.py:213-257` · **VERIFIED.**

### COLOR-7 — Normalize color to 48-bit hex · **P0** · validation
`#rrggbb` (6 hex) → each byte doubled to `#rrrrggggbbbb`; 12-hex kept as-is; **anything else → mid-grey `#888888888888`**.
`MotifColors.py:74-84` · **VERIFIED.** Any unrecognized token (incl. X11 names `Black`/`White`) silently becomes grey — not an error. **Root of BUG D-2.**

### COLOR-8 — Parse hex to RGB channels · **P1** · validation
12-hex `#(4)(4)(4)` → 16-bit channels; else 6-hex → 8-bit; else `[0,0,0]` (black).
`MotifColors.py:87-101` · **VERIFIED.** Malformed → black — a *different* fallback than COLOR-7's grey. In the normal pipeline the 12-digit branch always wins.

### COLOR-9 — Encode channel as 4-digit hex · **P1** · calculation
Integer 0–65535 → exactly 4 lowercase hex digits (place values 4096/256/16/1); 0 short-circuits to `"0000"`.
`MotifColors.py:54-61,260-264` · **VERIFIED.** `int2hex` truncates float input. **No upper clamp — a value ≥65536 raises IndexError** rather than clamping.

### COLOR-10 — Reduce 16bpp → 8bpp `#rrggbb` · **P0** · calculation
`#rrrrggggbbbb` → keep high byte of each channel: positions `[1:3][5:7][9:11]`.
`MotifColors.py:297-303` · **VERIFIED.** Truncation (drop low byte), not round-half-up. Applied to all 8 sets × 5 colors after derivation.

### COLOR-11 — 4-color mode collapses sets 5–8 to set 2 · **P0** · mapping
When `use_4_colors`, colorsets 5,6,7,8 are overwritten equal to colorset 2 (all 5 channels).
`MotifColors.py:266-271,291-295` · **VERIFIED.** Toggled by `n==4`. 4-color palettes expose distinct sets 1–4 and reuse 2 for 5–8.

### COLOR-12 — Palette = 8 lines, one base color each · **P0** · validation
`.dp` file read as `splitlines()`; first 8 entries (`palette[0..7]`) consumed as the 8 base colors.
`MotifColors.py:274-307` · **VERIFIED.** On-disk forms observed: `#rrrrggggbbbb` (Broica.dp), `#rrggbb` (BroicaMod.dp), X11 name (Black.dp). **No count validation — <8 lines raises IndexError; extra lines ignored.** UTF-8 assumed; CRLF tolerated by `splitlines()`.

### COLOR-13 — Default palette is Broica.dp, 8 colors · **P1** · default
No saved preference → `currentpalettefile="Broica.dp"`, `ncolors=8`, `ncolorstosave=8`.
`PicButton.py:117,123; cdepanel.py:199,1962` · `ncolorstosave` fixed at 8 regardless of mode (always persist 8 sets).

### COLOR-14 — Fixed colorset→UI-region mapping · **P1** · mapping
Colorset 6 → main window/menu bg+fg+bevels; colorset 4 → list widgets; colorset 2 → tooltips + panel background.
`ColorDialog.py:456-464,533-541; cdepanel.py:745-765` · Semantic roles: 5=general bevel, 6=menus/windows, 4=text fields/lists, 2=tooltip/panel, 1=accent, 8=destructive (see THEME-6).

### COLOR-15 — HSV nudge steps for tuning buttons · **P2** · calculation
On hue/sat/value adjust: bg → HSV, hue ±0.01, sat ×1.1/×0.9, value ×1.05/×0.95, re-encode.
`ColorDialog.py:68-73,226-246` · Clamps `hue>1→hue-1`, `sat>1→1`, `value>1→1`. **Contains BUG D-3** (`hue<0→1-hue` mirrors instead of wraps). Only bg is nudged; ts/bs/sel not recomputed.

### COLOR-16 — Panel/front-panel colorset assignment · **P2** · mapping
"Set panel color" controls assign colorset 8 (button 10) or 5 (button 15).
`ColorDialog.py:76-77,219-220; cdepanel.py:919-923`

### COLOR-17 — XPM recolor needs 4 named tokens · **P1** · policy
Source XPM with literal tokens `ts_color/bg_color/bs_color/sel_color` (first 20 lines) → substituted with derived hex of colorset N.
`MotifColors.py:329-348` · **VERIFIED.** Only 4 tokens (no `fg_color`), matching CDE's 4-color XPM convention. **Contains BUG D-4** (output written without line terminators).

---

# Domain 2 — Theme generation (per-toolkit output)

Source: `scripts/Theme*.py`, `BaseTheme.py`, `XfceDecor.py`, `OpenboxTheme.py`, `ThemeConstants.py`. The live palette (`Globals.colorshash`, keys `{bg,fg,ts,bs,sel}_color_N` for N=1..8) is translated into each toolkit's theme file format.

### THEME-1 — Map palette → GTK2 style blocks · **P0** · mapping
`gengtk2colors` writes `cdecolors.rc`: per colorset N=1..8 a `cde_style_N` (normal bg=bg, active/insensitive base=sel, insensitive fg/text=bs) and `cde_style_sel_N` (bg=sel), plus a top `gtk-color-scheme` from colorset 5.
`ThemeGtk.py:19-110` · SELECTED state inverts fg/bg deliberately. **Defect:** color-scheme string uses `//n` instead of `\n` (D-5).

### THEME-2 — Map palette → GTK3 named colors + font · **P0** · mapping
`gengtk3colors` writes `cdecolors.css`: `@define-color {bg,fg,ts,bs,sel}_color_N` for N=1..8 + universal `* { font-family; font-size:<n>px }`.
`ThemeGtk.py:115-155` · font-size unquoted, in px (quoting breaks it). Same `@define-color` set reused by GTK4.

### THEME-3 — Generate GTK4 CSS anchored to colorset 5 · **P0** · mapping
`gengtk4css` defines the 8 colorsets + font + widget rules where window/button/entry/menu bg=`@bg_color_5`, text=`@fg_color_5`, borders=`@bs_color_5`, `:hover`=`@sel_color_5`, `:active`=`@bs_color_5`.
`ThemeGtk.py:267-348` · Colorset 5 is the canonical general-widget set. Button border fixed `1px solid`.

### THEME-4 — Recolor GTK2 sprite sheet per colorset (4,5,6) · **P0** · mapping
`updateThemeImages` replaces 6 hardcoded source hex in `img2/resource.indexed.png` with the palette's colors for set 5, then 6, then 4, and slices into per-widget PNGs (via `spriteLWHXYgtk2` rects) into `img2/colorset{5,6,4}`.
`ThemeGtk.py:170-255` · Source→target map fixed; note `#eda86e`→`bg_color_1` always, regardless of active colorset. Sprite rect stored L,W,H,X,Y → QRect(x,y,w,h).

### THEME-5 — GTK4 assets fall back to GTK2 sheet copy · **P2** · default
`updateThemeImagesGtk4` ensures `img4/` and copies `img2/resource.indexed.png` → `img4/` (no recolor).
`ThemeGtk.py:351-368`

### THEME-6 — Map CDE colors → libadwaita/GNOME roles · **P0** · mapping
`_write_user_gtk_overrides` writes identical CSS to `~/.config/gtk-4.0/gtk.css` and `gtk-3.0/gtk.css`: window=set5, view/text=set4, headerbar/dialog/popover=set6, sidebar=set5 sel, accent=set1, destructive/error=set8, success=set4 bg, warning=set1 bg.
`ThemeXfce.py:244-323` · Needed because libadwaita ignores `/Net/ThemeName` and `~/.themes`. Config dirs `exist_ok=True`.

### THEME-7 — XFWM4 decoration geometry · **P0** · calculation
Given `internalborderwidth` (ibw) and `internaltitleheight` (ith): `tbw=ibw+3`, `tth=ith+3`, `tdh=tbw+tth`; all decor sprites drawn at these dims.
`XfceDecor.py:408-423` · Module defaults ibw=3, ith=22 (`:16-17`). Magic `+3` on both. Formula duplicated at module level (`:30-32`).

### THEME-8 — Active/inactive decorations from colorsets 1 & 2 · **P0** · mapping
`genXfceDecor` draws `inactive` first (colorset 2), then `active` (colorset 1), writing `<element>-<state>.png`.
`XfceDecor.py:408-423` · Order matters: pressed-state images exist only in the active variant and must overwrite (comment `:399-406`).

### THEME-9 — Window-control glyph sizing · **P1** · calculation
Button cell width `w = tdh-tbw-1`; glyph half-extents as fractions of w: menu 0.70/0.17, shade 0.70/0.24, maximize 0.60, close 0.45, stick/shade delta 0.40.
`XfceDecor.py:214-397` · All `int(w*factor/2.0)`; min clamp dy<2→2.

### THEME-10 — XFWM4 themerc colors + centered title · **P0** · mapping
`genXfwmThemerc` writes `themerc`: active from colorset 1 (color/hilight/shadow=bg1/ts1/bs1, text=fg1), inactive from colorset 2; `title_vertical_offset=(ibw+2)/2.0`.
`XfceDecor.py:428-471` · Hardcoded: `full_width_title=true`, `button_offset=0`, `button_spacing=0`, shadows/opacity 0, `show_app_icon=false`, `title_horizontal_offset=1`.

### THEME-11 — XFWM4 button layout / title font / dialog headers · **P1** · policy
`XfceDecor.init` sets xfwm4 theme=`cdetheme`, button layout=`O|THCM`, title font=`<font> <style> <titlefontsize>`, placement=center, Xft antialias per opts, and `/Gtk/DialogsUseHeader=0`.
`XfceDecor.py:474-494` · `titlefontsize=int(ith*titlefontfactor)`.

### THEME-12 — Per-workspace backdrops colorized to workspace colorset · **P0** · mapping
For each workspace i, `prepareBackDrops` colorizes source `<backdropsrc>.pm` → `BACKDROP<i>.xpm` via `colorize_bg` with that workspace's colorset, then (if ImageMagick) → `BACKDROP<i>.png`.
`ThemeBackdrops.py:27-53` · Naming `<name>.pm → BACKDROP<i>.xpm → BACKDROP<i>.png`. Workspaces 1..nworkspaces. `convert` only if `Globals.convertversion>0`.

### THEME-13 — Scale-to-height only for Gradient backdrops · **P1** · policy
If backdrop name == `"Gradient"` set `scaletoheight=True` (adds `-geometry x<screenHeight>`); else no scaling.
`ThemeBackdrops.py:33-42` · `screenHeight` from primary screen (default 600).

### THEME-14 — XFCE image-style by backdrop type · **P1** · mapping
`"Gradient"` → STRETCHED (3); any other → TILED (2).
`ThemeBackdrops.py:114-119` · Style enum NONE=0..ZOOMED=5. CDE tiles patterns, stretches gradients.

### THEME-15 — Set XFCE backdrop across all monitor paths, 0-based · **P1** · policy
`setXfBackdrop` validates `BACKDROP<n>.png` exists (abort if missing), converts 1-based → 0-based `workspace<n-1>`, sets `last-image`+`image-style` on every discovered monitor path via xfconf-query.
`ThemeBackdrops.py:188-247` · XFCE workspaces 0-indexed vs app's 1-indexed. Default fallback `/backdrop/screen0/monitor0/workspace`.

### THEME-16 — Enable multi-workspace backdrop mode first · **P1** · policy
`initXfceBackdops` forces `/backdrop/single-workspace-mode=false`, then sets each workspace's backdrop.
`ThemeBackdrops.py:121-142` · Without this, per-workspace backdrops don't display.

### THEME-17 — Fixed CDE constants for LXQt/Openbox · **P0** · default
LXQt/Openbox path ignores the live palette; uses hardcoded constants: active title `#4e5d89`, inactive `#a0a0a0`, menu `#dcdcdc`, active menu/tooltip `#4e5d89`, fonts `Sans 10`/`Sans Bold 10`, layout `menu:minimize,maximize,close`, icon theme `NsCDE`, cursor `cde`.
`ThemeConstants.py:10-39` · **Divergence: LXQt/Openbox themes do NOT honor the user's palette** — SME should confirm intended. "DO NOT MODIFY" comment is not enforced.

### THEME-18 — Generate Openbox themerc from constants · **P0** · mapping
`_create_openbox_theme` writes `openbox-3/themerc` mapping active/inactive title, border (`COLOR_BORDER`, width 1), menu/active-menu/tooltip to the constants; `window.*.bg: flat`.
`OpenboxTheme.py:260-335` · Atomic write (`.tmp`+fsync+rename, chmod 0644).

### THEME-19 — Fixed close-button XPM for Openbox · **P2** · default
`_create_button_images` writes a 16×16 `close.xpm`: bg `#4e5d89`, red `#ff0000` X.
`OpenboxTheme.py:385-419` · Only close generated; max/iconify dirs created but empty. Red X hardcoded, inconsistent with palette.

### THEME-20 — Openbox index.theme metadata · **P1** · default
`_create_theme_metadata` writes `index.theme`: `Name=cdetheme-lxqt`, `Comment=CDE-style theme for Openbox`, `Type=X-Theme`.
`OpenboxTheme.py:209-243`

### THEME-21 — Toggle cdetheme↔cdetheme1 to force GTK reload · **P1** · policy
`_update_gtk_theme` flips `cur_theme` between `cdetheme`/`cdetheme1` and sets `/Net/ThemeName` (and xfwm4 theme if windecs) so GTK detects a change.
`ThemeXfce.py:190-238` · Both are symlinks to the same dir; requires `cdetheme1` symlink from init. Without toggling GTK ignores in-place edits.

### THEME-22 — Regenerate GTK color files that have a target dir · **P1** · validation
`_update_gtk_theme` writes GTK2 `cdecolors.rc`, GTK3.16 & 3.20 `cdecolors.css`, GTK4 `cdecolors.css` — each only if its parent dir exists (`os.path.isdir` guard).
`ThemeXfce.py:190-210` · Both GTK3.16/3.20 written for compat.

### THEME-23 — Icon theme order NsCDE → CDE-Reborn · **P1** · default
`apply_icons` searches `~/.local/share/icons`, `~/.icons`, `/usr/share/icons` for `NsCDE` first then `CDE-Reborn`; sets `/Net/IconThemeName` to first found; warns+False if neither.
`ThemeXfce.py:117-143` · Cursor `cde`, font `Sans 10` hardcoded (`:145-167`).

### THEME-24 — Install theme skeleton + symlink on first run · **P0** · validation
`init_theme` ensures `~/.themes`, copies `cdethemedirsrc`→`themedir` if absent (symlinks=True), (re)creates `cdetheme1` symlink.
`ThemeXfce.py:29-62` · Returns False if `~/.themes` uncreatable. Underpins THEME-21.

### THEME-25 — Trigger xfdesktop reload after backdrop · **P2** · policy
After xfconf backdrop set, always `xfdesktop --reload` + `pkill -USR1 xfdesktop`; only on xfconf failure fall back to feh then ImageMagick `display`.
`ThemeBackdrops.py:161-276` · feh mode by style: TILED→--bg-tile, STRETCHED/ZOOMED→--bg-fill, SCALED→--bg-max, CENTERED→--bg-center.

### THEME-26 — Default to workspace 1 if undeterminable · **P2** · default
On XFCE `update_theme`, if current workspace unreadable, default to 1.
`ThemeXfce.py:76-90`

---

# Domain 3 — Panel, drawers, app resolution, install

Source: `scripts/cdepanel.py`, `DefaultApps.py`, `GenDefaultDrawersAndLayout.py`, `Drawer.py`, `WorkspaceFuncs.py`, `DesktopEnvironment.py`, `install.py`.

### PANEL-1 — Detect DE from XDG/session/process · **P1** · mapping
`XDG_CURRENT_DESKTOP` (upper) substring → xfce/mate/lxqt/lxde/cinnamon/gnome/kde; else `DESKTOP_SESSION` (lower); else `ps -eo comm`; else `unknown`.
`DefaultApps.py:94-139` · Order matters (LXQT before LXDE). `ps` timeout 5s.

### PANEL-2 — 6-level default-app resolution cascade · **P0** · policy
`get_default_app(category)` returns first `.desktop` with non-empty Exec via: (1) DE config, (2) XDG mimeapps.list, (3) xdg-settings/xdg-mime, (4) env `$BROWSER/$EDITOR/$TERMINAL`, (5) Debian alternatives, (6) well-known basename scan; else None.
`DefaultApps.py:845-961` · Every candidate passes `_has_exec`. Cached per-category.

### PANEL-3 — `.desktop` valid only if exists + non-empty Exec · **P0** · validation
Accepted only if file exists and has an `Exec=` line with non-empty value; first `Exec=` wins.
`DefaultApps.py:419-430` · The gate on every resolution level.

### PANEL-4 — MIME-type map per category · **P1** · mapping
browser→http/https/text-html; calendar→text/calendar,webcal; file-manager→inode/directory; email→mailto,rfc822; text-editor→text/plain; image-viewer→jpeg,png; pdf-viewer→application/pdf.
`DefaultApps.py:175-187` · **terminal/calculator/mixer/settings have empty MIME lists** — never resolve via steps 2/3.

### PANEL-5 — mimeapps.list priority order · **P1** · policy
user → `.config` → `.local/share` → `/etc/xdg` → `/etc/xdg/{de}-` → `/usr/share/{de}-` → (mate only) mate defaults → `/usr/share/applications/mimeapps.list` → `defaults.list`.
`DefaultApps.py:517-576` · Sections `Default Applications` then `Added Associations`; value split on `;`, first non-empty wins.

### PANEL-6 — XFCE helper-name dereference · **P2** · mapping
xfce `helpers.rc` yields a helper name → read helper `.desktop` from xfce4/helpers dirs, take first `X-XFCE-Commands=` exe, match a `.desktop`; else treat helper name as the exe.
`DefaultApps.py:583-647,879-900`

### PANEL-7 — Match `.desktop` by basename then Exec scan · **P1** · mapping
Try `{basename}.desktop` and `{basename}-browser.desktop` across dirs; else scan every `.desktop`'s first Exec and match `basename(arg0)==basename(exe)`.
`DefaultApps.py:442-480` · Dirs include system/local/user, kde4, snapd, flatpak (system+user).

### PANEL-8 — Debian alternatives resolution · **P2** · mapping
browser/terminal/text-editor → `x-www-browser`/`x-terminal-emulator`/`editor`: read `/etc/alternatives/{name}` symlink if a real file, else parse `update-alternatives --query`.
`DefaultApps.py:811-835,940-952` · 5s timeout.

### PANEL-9 — Infer category from drawer/filename · **P1** · mapping
Match drawer name (lower) against `_CATEGORY_HINTS` first; else basename (stripped of `.desktop`, reverse-DNS, DE prefixes) substring-matched.
`DefaultApps.py:1009-1072` · e.g. internet→browser, office→calendar, multimedia→mixer.

### PANEL-10 — Self-heal broken layout `.desktop` via DefaultApps · **P0** · policy
If a layout entry's `.desktop` lacks a valid Exec, infer its category and substitute `get_default_app(category)`; if no fallback, keep the original (broken) path.
`DefaultApps.py:1075-1097` · Runtime bridge between static layout and installed apps.

### PANEL-11 — Build per-category app catalog · **P0** · mapping
Each `.desktop` with `Type=Application` and ≥1 recognized category is added to that category's list + `allapps`; uncategorized dropped.
`GenDefaultDrawersAndLayout.py:267-322,338-379` · 16 recognized groups. Empty `Categories=` → `Utility`.

### PANEL-12 — Category aliases + ignore list · **P1** · mapping
Aliases Audio/AudioVideo→Multimedia, Network→Internet, Game→Games, Utility→Utilities, GTK/GNOME→dropped; keep only `application_groups`; skip dupes.
`GenDefaultDrawersAndLayout.py:169-170,255-264` · `ignoreList`: evince-previewer, Ted, wingide3.2, python3.4, feh, xfce4-power-manager-settings (substring skip).

### PANEL-13 — Order drawer contents by preferred-apps first · **P1** · policy
Preferred apps present on system (exact or canonical match) go first, rest follow; canonical strips `.desktop`, snap `_` prefix, flatpak dotted suffix.
`GenDefaultDrawersAndLayout.py:400-450` · Preferred-but-absent apps silently omitted.

### PANEL-14 — Cap + reverse drawer contents · **P1** · calculation
Given `nitems`(=12): keep at most `nitems-2` entries, write reversed so most-preferred is at the bottom (nearest mouse).
`GenDefaultDrawersAndLayout.py:452-476` · `nmax=10`. **BUG D-6: off-by-one** — `append` before `if n>nmax:break` admits ~11–12.

### PANEL-15 — Auto-detect calendar with blocklist · **P1** · policy
Query xdg-mime for text/calendar+webcal, skip blocklisted handlers, resolve `.desktop`; else hardcoded candidate list; else `get_default_calendar()`; else `NOAPP`.
`GenDefaultDrawersAndLayout.py:512-571` · Blocklist: office suites, thunderbird, editors, wine, etc. Candidates prefer orage/xfcalendar/GNOME Calendar/gsimplecal then bundled cdemotif-calendar.

### PANEL-16 — Fixed default front-panel layout · **P0** · default
Default layout: clock(calendar), date(calendar, Office drawer if present), file-manager, terminal, Internet, workspacebuttons, System printer, DesktopSettings, Utilities appfinder, Documentation help, Multimedia.
`GenDefaultDrawersAndLayout.py:573-592` · cdemotif-* wrappers point to real apps but render CDE icons.

### PANEL-17 — Parse layout lines into panel buttons · **P0** · mapping
Empty lines skipped; `workspacebuttons` inserts pager block; <3 fields → warn+skip; `NOAPP`→empty app, `NODRAWER`→no drawer; field0 of clock/date/launcher selects widget type.
`cdepanel.py:573-622` · Missing drawer file → warn + treat as no drawer.

### PANEL-18 — Insert drawer button only if file exists · **P1** · validation
If `os.path.isfile(drawerfile)` → live `drawerbuttonclosed`; else `drawerbuttonempty`.
`cdepanel.py:1385-1412,1415-1448,1450-1486` · Same guard for combo/date/clock.

### PANEL-19 — Save layout by re-serializing widgets · **P1** · policy
Copy old `layout`→`layout.backup`, write each VBox as `{buttontype} {app|NOAPP} {drawer|NODRAWER}`; left-pager-spacer → `workspacebuttons`.
`cdepanel.py:675-708` · Backup via shelled `cp`.

### PANEL-20 — Panel scale factor from 85px baseline · **P1** · calculation
`Globals.scalefactor = initialheight / 85`; all sprite/drawer geometry scales by it.
`cdepanel.py:242,954-967` · 85 = design baseline & default height. `scalingTo1()` resets to 85.0.

### PANEL-21 — Clamp sharpness 0..4 · **P2** · validation
`opts.sharp` clamped max 4 (with screen-damage warning), min 0.
`cdepanel.py:998-1006` · Saturation has no clamp (×1.1/×0.9 per step).

### PANEL-22 — Restrict palette to 4 or 8 colors · **P2** · validation
`setNColors(N)` allows only 4 or 8; anything else coerced to 8. `toggleNColors` flips.
`cdepanel.py:925-936` · Saving with ncolors=4 preserves colors 5–8 from disk.

### PANEL-23 — Workspace pager in two-row grid · **P1** · calculation
`nworkspaces//2` columns × 2 rows; top=col+1, bottom=col+1+`nworkspaces//2`.
`cdepanel.py:1488-1531` · **Odd nworkspaces loses the last** (integer `//2`). Default 6.

### PANEL-24 — Workspace color with default fallback · **P2** · default
Return `workspacecolors[N]` or `defaultworkspacecolor`(=2) if N out of range.
`cdepanel.py:1715-1719` · `workspacecolors=[0,8,5,6,7,2,2,2,2,2,2]`.

### PANEL-25 — Fill missing config options from defaults · **P0** · default
`opts.addMissing(defaultopts)` fills any absent key: height 85, env xfce, 6 workspaces, 8 colors, panelcolor 5, palette Broica.dp, lock `xflock4`, exit `xfce4-session-logout`, font DejaVu Serif 14, 8 items/drawer, etc. Never overwrites existing values.
`cdepanel.py:191-224`

### PANEL-26 — Position drawer above its button · **P1** · calculation
Screen x = panelX+vboxX; y = panelY − drawerHeight + 3 (bottom overlaps panel top).
`cdepanel.py:1567-1577` · Bottom position preserved as drawer grows.

### PANEL-27 — Icon-cache notice only on first run · **P2** · policy
If `notfirstrun` marker absent, create it + show icon-caching message; suppressed thereafter.
`cdepanel.py:337-344`

### PANEL-28 — Panel + drawers sticky on all workspaces · **P1** · policy
Window matching the exe → `_NET_WM_DESKTOP=0xFFFFFFFF` + `_NET_WM_STATE_STICKY`, retried on 50ms timer until it appears in the client list.
`cdepanel.py:358-364; WorkspaceFuncs.py:48-51,378-392` · Drawer sticky on 500ms one-shot.

### PANEL-29 — Match window to panel exe by WM_CLASS · **P1** · mapping
Match if any WM_CLASS equals the exe name / its ext-stripped base, or contains it as regex substring.
`WorkspaceFuncs.py:32-46` · `EXECUTABLE='cdepanel'`. Substring match can over-match.

### PANEL-30 — Wrap-around workspace switching · **P2** · calculation
next=C+1 (wrap to 1 if >N); prev=C−1 (wrap to N if <1). 1-based internal, 0-based to EWMH.
`WorkspaceFuncs.py:453-481,434-439` · `getCurrentWorkspace` defaults to 1 on error.

### PANEL-31 — Launch `.desktop` via gtk-launch (+ special cases) · **P0** · policy
On click: nonexistent → ignore; Name `CDE/Motif Settings` → in-app config; path contains `orage` & orage absent → `xdg-open "calendar:"`; else `gtk-launch {basename}` if present; else run extracted command.
`WorkspaceFuncs.py:236-289` · Basename shell-quoted (SEC-002).

### PANEL-32 — Extract command from Exec line · **P1** · calculation
Take `Exec=`, drop dir, strip `%`-field-codes and trailing, split on spaces, use last word as exe name.
`WorkspaceFuncs.py:176-190` · "Last word" heuristic; `env VAR=x app` wrappers break it.

### PANEL-33 — Identify launched PID via ps · **P2** · calculation
`ps --sort=start_time uxa | grep {command}`, take 3rd-from-last line; `dummypid` added then purged after 5s.
`WorkspaceFuncs.py:150-173,330-333` · Command shell-quoted (SEC-001).

### PANEL-34 — Drag threshold 30px · **P2** · validation
Pointer move <30px (Euclidean) from press → click/launch; ≥30px → drag the `.desktop`. Right-button ignored.
`Drawer.py:436-437,469-484`

### PANEL-35 — Always append app-manager entry (unsaved) · **P1** · policy
Every opened drawer appends the app-browser entry marked `noSave=True` (never persisted); clicking it keeps the drawer open for drag-in.
`Drawer.py:44-49,62-67,512-530` · Regex `.*cdemotif-install-icon.*` keeps drawer open; all other launches close it.

### PANEL-36 — Skip invalid entries loading a drawer · **P1** · validation
Blank lines skipped; each non-blank must be an existing file path; non-existent reported + skipped.
`Drawer.py:52-61` · Paths resolved via snap/flatpak resolution before use.

### PANEL-37 — Persist dropped apps to drawer file · **P1** · policy
Dropped `.desktop` URL → add entry, rewrite file (all non-`noSave`, one path/line), reposition to keep bottom anchored.
`Drawer.py:130-149,62-67` · Only URL mime-data accepted.

### PANEL-38 — Drawer size from widest entry · **P2** · calculation
Each entry width = widest entry's width; stack vertically; height=total stacked; width=widest−1.
`Drawer.py:84-108` · `−1` corrects 1px overshoot. Entry base H0=42, spacers 9.

### PANEL-39 — Config dir fixed `~/.config/CdePanel`, auto-create · **P0** · policy
If absent, copy bundled config, cdemotif `.desktop`s, panel icons, NsCDE (if present & not installed) into home, then `GenDefaultDrawersAndLayout.generate(configdir, 12)`.
`cdepanel.py:1777-1837` · Fixed targets: config→`~/.config/CdePanel`, apps→`~/.local/share/applications`, icons→`~/.local/share/icons/hicolor/48x48/apps`, NsCDE→`~/.local/share/icons/NsCDE`. Any copy failure → `sys.exit()`.

### PANEL-40 — Require config file or abort · **P0** · validation
If `configdir/config` absent, print error + `sys.exit()`.
`cdepanel.py:1844-1851` · **BUG D-7:** error path references undefined `configfile` → NameError before the intended exit.

### PANEL-41 — Warn on missing external programs · **P1** · validation
Missing `convert` → warn (icon/backdrop gen); missing `gtk-launch` → warn (launch); missing `orage` → note; any warning → blocking dialog.
`cdepanel.py:1910-1943` · `cmdExists` runs `{cmd} --version`.

### PANEL-42 — Assume ImageMagick v7 if unparseable · **P2** · default
Parse `convert --version` major as int; on failure default to 7.
`cdepanel.py:1889-1908`

### PANEL-43 — Choose source root by packaging · **P1** · policy
PyInstaller (`sys._MEIPASS`) → `distdir=_MEIPASS`, `cdethemedirsrc=_MEIPASS/cdetheme`; else file-relative. Theme target `~/.themes/cdetheme`.
`cdepanel.py:1947-1960` · `ld_library_path` hardcoded `/lib:/lib64:/usr` under PyInstaller.

### PANEL-44 — App-browser fallback chain · **P2** · default
Return first existing of: cdemotif-install-icon, cdemotif-appfinder, xfce4-appfinder, Thunar, org.kde.dolphin.
`cdepanel.py:1739-1752` · **BUG D-8:** if none exist, `desktopentrypath` unbound → NameError.

### PANEL-45 — Number new drawer by max existing +1 · **P2** · calculation
List `drawers/Drawer*` naturally sorted, parse trailing number of last, +1, `touch Drawer{N+1}`.
`cdepanel.py:1266-1279` · Shells `ls -v`+`touch`. **BUG D-9:** no `Drawer*` → regex match None → AttributeError.

### PANEL-46 — Independent DE detector with XFCE fallback theming · **P1** · mapping
`DesktopEnvironment.detect_desktop_environment` matches xfce/lxqt/gnome (else `ps -e` scan); `get_environment_module` loads XfceTheme for xfce, LxqtTheme for lxqt, XfceTheme for everything else (incl. ImportError).
`DesktopEnvironment.py:27-100` · **A SECOND, narrower DE detector** than PANEL-1 (3 vs 7 DEs). See D-10.

### PANEL-47 — Detect ARM/Termux at install (informational) · **P2** · mapping
`platform.machine()` aarch64/armv7l/armv6l/arm → `IS_ARM`; `/data/data/com.termux` exists → `IS_TERMUX`; both printed only.
`install.py:24-27,204-213` · Detected but **not used to alter install behavior**.

### PANEL-48 — Verify source files before install · **P0** · validation
Require dirs `scripts/CdePanel`, gtk-2.0/3.16/3.20/4.0, backdrops, palettes, img2, xfwm4 and files `startpanel`, `index.theme`, `scripts/cdepanel.py`; any missing → print each + `sys.exit(1)`.
`install.py:44-73` · Hard gate before any copy.

### PANEL-49 — Respect `--force` on overwrite · **P1** · policy
Existing target: without `--force` skip (keep); with `--force` remove+re-copy. Interactive prompt `Install CDE Panel? [Y/n]` unless `--force`.
`install.py:75-88,109-126,216-220` · Theme copy ignores `.git/.idea/.venv/__pycache__/legacy_*/*.pyc/install.py`.

### PANEL-50 — Fixed install target layout · **P0** · policy
theme→`~/.themes/cdetheme` (+`cdetheme1` symlink), config→`~/.config/CdePanel`, `.desktop`→`~/.local/share/applications`, icons→`~/.local/share/icons/hicolor/48x48/apps`, NsCDE→`~/.local/share/icons/NsCDE`; `startpanel` chmod 0755.
`install.py:36-42,109-169` · Icon cache refreshed via `gtk-update-icon-cache` if present. Matches runtime expectations (PANEL-39).

### PANEL-51 — Uninstall only CDE-owned files · **P1** · policy
`--uninstall` (confirm `[y/N]`, default No): remove theme dir/symlink, config dir, NsCDE dir, the two generated `gtk.css`, all `cdemotif-*.desktop`, and only hicolor icons that also exist in the source xpm dir; pip packages left intact.
`install.py:245-317` · Scoped icon removal avoids deleting unrelated icons. Safer default (No) than install (Yes).

---

# Known defects & SME questions

These are behaviors the modernized rewrite must consciously **preserve or fix** — do not silently change them. Numbered `D-n` and referenced from the rules above.

| # | Severity | Defect | Location | Preserve or fix? |
|---|----------|--------|----------|------------------|
| D-1 | **High** | Dark-bg bottom-shadow **green channel derived from red input** (`color_value = bg_color[0]` before assigning `bs_color[1]`). Color-shifts the bottom shadow on non-grey dark backgrounds. Light/medium paths are correct. | `MotifColors.py:153-155` | Almost certainly a bug — but fixing it **changes the rendered theme** for dark palettes; needs a golden-master decision. |
| D-2 | **High** | **X11 color names → grey.** `Black`/`White` (and any non-hex token) fail the hex regex and fall through to `#888888888888`. `Black.dp`/`BlackWhite.dp` palettes render as uniform grey. | `MotifColors.py:74-84` | Add name→RGB resolution, or confirm those palettes are dead. |
| D-3 | Low | HSV **negative-hue wrap is wrong**: `hue<0 → 1-hue` mirrors instead of wrapping (should be `hue+1`). | `ColorDialog.py:237` | Fix; low blast radius. |
| D-4 | Medium | `colorize_bg` writes the output XPM with **no line terminators** (`f.write(l)` in a loop) → whole file on one line. | `MotifColors.py:346-348` | Fix (append `\n`) — unless a downstream consumer tolerates it. Verify against actual generated backdrops. |
| D-5 | Low | GTK2 `gtk-color-scheme` string uses literal `//n` instead of `\n`. Likely malformed scheme line. | `ThemeGtk.py:~29` | Fix. |
| D-6 | Low | Drawer-cap **off-by-one**: `append` before `if n>nmax:break` admits ~11–12 vs nominal 10. | `GenDefaultDrawersAndLayout.py:455-476` | Confirm intended max items/drawer vs `opts.nitemsindrawers`(=8). |
| D-7 | Medium | Config-missing path references undefined `configfile` → **NameError instead of clean exit**. | `cdepanel.py:1850` | Fix. |
| D-8 | Medium | `findAppBrowser` returns unbound `desktopentrypath` if all 5 fallbacks absent → NameError. | `cdepanel.py:1739-1752` | Fix. |
| D-9 | Low | `newDrawerFile` regex-matches `None` if no `Drawer*` exists → AttributeError. | `cdepanel.py:1266-1279` | Fix; also replace `ls -v` shell-out. |
| D-10 | Medium | **Two independent DE detectors** disagree in scope (7 DEs in `DefaultApps` vs 3 in `DesktopEnvironment`, latter folds all else into XFCE theming). Divergence risk. | `DefaultApps.py:94-139` vs `DesktopEnvironment.py:27-64` | Consolidate to one detector in the rewrite. |
| — | Info | Dead code: shadowed module-level `palette` list; `Drawer.keyPressEvent` unreachable tail; `XmLIGHT_FACTOR=0` makes the `light` term dead; several LXQt/Openbox fallback paths reference unimported modules (`tempfile`/`datetime`/`time`) or unset `self.cache_dir` → would raise if reached. | various | Drop in the rewrite. |

**Security note:** the `shell=True` command-injection class (SEC-004/007/008, still open in `MiscFun.py`) is tracked separately in `SECURITY_FINDINGS.md`; the `shlex.quote`/`shell=False` usage referenced above (SEC-001/002/003/005/006) is already remediated. No hardcoded credentials or instruction-injection strings were found in the mined files.
