# CDE 1.5.2 — Data Objects

**System:** `cde` · **Source:** `legacy/cde/` · **Generated:** 2026-07-07 (companion to `BUSINESS_RULES.md`)

The domain entities and DTOs the code passes around. Most are ad-hoc dicts/module-globals rather than classes — a modernized rewrite would formalize these as typed models. Ordered from core domain outward.

---

## Core color model

### `Colorset` (the central domain entity)
Five parallel colors, indexed **1..8**. Held as module-global lists `bg`, `fg`, `bs`, `ts`, `sel` (each length 9, **index 0 unused**).

| Field | Meaning |
|-------|---------|
| `bg` | background / base color (the only one read from the palette file) |
| `fg` | foreground / text (derived: black or white by brightness) |
| `ts` | top-shadow / highlight (derived) |
| `bs` | bottom-shadow / shadow (derived) |
| `sel` | select color (derived) |

**Citation:** `scripts/MotifColors.py:17-21, 285-290`
**Semantic role of each set** (see COLOR-14 / THEME-6): 1=accent, 2=tooltip/panel, 4=text fields/lists, 5=general widget/bevel, 6=windows/menus, 8=destructive; 3/7 general.

### `colorshash` (flattened colorset dict — the wire format)
The 8 colorsets flattened into a single dict passed to all theme generators.
Keys: `bg_color_N`, `fg_color_N`, `ts_color_N`, `bs_color_N`, `sel_color_N` for **N=1..8** (40 keys). Values are `#rrggbb` after `round_colors_6`, or `#rrrrggggbbbb` before it.
**Citation:** `scripts/MotifColors.py:320-327`; consumed at `ThemeGtk.py:32-37`, `XfceDecor.py:416-423`, `ThemeXfce.py:252-262`, `ColorDialog.py:447-464`.

### `Color` (a palette token)
A single base color as stored in a `.dp` file line. Accepted forms:
- `#rrrrggggbbbb` (48-bit, e.g. `Broica.dp`)
- `#rrggbb` (24-bit, e.g. `BroicaMod.dp`)
- X11 name string (e.g. `Black.dp`) — **note: silently becomes grey, defect D-2**

**Citation:** `scripts/MotifColors.py:74-101`; palette files under `palettes/`.

### `Palette`
Ordered list of **8** base colors read from a `.dp` file (`readPalette` → `splitlines()`, first 8 used). The palette *library* is the directory of `.dp` files; current selection is `opts.currentpalettefile`, list is `Globals.palettes`.
**Citation:** `scripts/MotifColors.py:305-307`; `scripts/ColorDialog.py:271-279`.

---

## Theme-generation objects

### `opts` (Options — the master config object)
The single settings object threaded through panel + theme generation. Loaded from `~/.config/CdePanel/config`; missing keys filled by `addMissing(defaultopts)` (PANEL-25).

Selected fields: `currentpalettefile`, `ncolors` (4|8), `initialheight` (85), `environment` (xfce), `nworkspaces` (6), `panelcolor` (5), `saturation`, `sharp` (0..4), `workspacecolors[]`, `workspacelabels[]`, `workspacebackdrops[]`, `lockbuttoncommand` (`xflock4`), `exitbuttoncommand` (`xfce4-session-logout`), `nitemsindrawers` (8), `font`/`fontStyle`/`fontSize`, `internalborderwidth` (3), `internaltitleheight` (22), `titlefontfactor`, `fontantialias`, `themeBackdrops`/`themeWindecs`/`themeGtk` (feature toggles).
**Citation:** `scripts/cdepanel.py:191-224`; `scripts/ThemeXfce.py:72-104`; `scripts/XfceDecor.py:428-478`.

### `Globals` (runtime paths, fonts, derived state)
Module of process-wide values. Fields: `themedir`, `cdethemedirsrc`, `backdropdir`, `palettedir`, `convertversion`, `scalefactor`, `EXECUTABLE` (`cdepanel`), `colorshash`, `font`/`fontStyle`/`fontSize`, `palettes`, `ncolorstosave` (8).
**Citation:** `scripts/Globals.py`; used at `ThemeXfce.py:47-50`, `ThemeBackdrops.py:39-51`, `cdepanel.py:242,311`.

### `Decor spec` (XfceDecor module state)
Window-decoration geometry. Fields: `ibw` (inner border width, 3), `ith` (inner title height, 22), `bs`/`bg`/`ts` (shadow/base/highlight colors), derived `tbw` (=ibw+3), `tth` (=ith+3), `tdh` (=tbw+tth).
**Citation:** `scripts/XfceDecor.py:16-32, 408-423`. See THEME-7.

### `Sprite atlas descriptor` (`spriteLWHXYgtk2` / `spriteLWHXYgtk4`)
List of atlas entries slicing the pixmap sheet; each entry `[label, W, H, X, Y]` → converted to `QRect(x, y, w, h)`.
**Citation:** `scripts/ThemeGtk.py:10-11, 197-202`; `scripts/SpritesGtk2.py`, `SpritesGtk4.py`.

### `Theme name constants` / LXQt-Openbox dir maps
`THEME_BASE_NAME='cdetheme'`, `THEME_XFCE`, `THEME_LXQT='cdetheme-lxqt'`, `THEME_GTK` plus fixed CDE colors/fonts.
LXQt/Openbox theme-dir maps: dicts keyed `themes/icons/local_share/lxqt/openbox/backgrounds/cache` (LxqtTheme) and `themes/openbox/config/local_share/cache` (OpenboxTheme).
**Citation:** `scripts/ThemeConstants.py:10-39`; `scripts/ThemeLxqt.py:79-87`; `scripts/OpenboxTheme.py:89-95`.

---

## Panel / drawer / app objects

### `app-entry` — a parsed `.desktop` file
Two representations exist:

**`dtItem`** (catalog generation): `fileName`, `Name`, `Comment`, `Exec` (%-codes stripped), `Terminal`, `Type` (kept only if `Application`), `Icon` (resolved against `{share}/pixmaps/`), `Categories`.
**Citation:** `scripts/GenDefaultDrawersAndLayout.py:178-230`.

**`DrawerEntry1`** (launchable drawer item): `desktopentrypath`, `labeltext` (Name), `command` (Exec), `iconfile`, `noSave`, `dragThreshold` (30), base height `h0=42`.
**Citation:** `scripts/Drawer.py:370-441`.

### `drawer`
Fields: `drawerfile`, `mainwindow`, `originatingbutton`, `x0`, `y0`, `y0bottom` (anchored bottom), class-level `instancelist` (all open drawers).
**Citation:** `scripts/Drawer.py:16-49`; `scripts/cdepanel.py:1542-1558`.

### `panel-button` / `combo-button` (VBox flags)
A panel cell. Flags: `desktopentrypath`, `drawerfile`, `isComboButton`, `isClock`, `isDate`, `isLeftPagerSpacer`, `isRightPagerSpacer`; child PicButton flags `isLauncher`, `isDrawer`, `isWorkspaceButton`. These flags drive both the context menu and layout save.
**Citation:** `scripts/cdepanel.py:1385-1390, 1416-1419, 1452-1456, 1333-1348, 1509-1526`.

### `workspace` / `workspace-button`
Fields: `workspacenr` (1-based internally, 0-based to EWMH), `workspacecolor`, `workspacelabel` (`Zero`..`Seven`), `workspacebackdrop`. Color index list `workspacecolors=[0,8,5,6,7,2,2,2,2,2,2]`, `defaultworkspacecolor=2`.
**Citation:** `scripts/cdepanel.py:1494-1528, 733-740, 1709-1719`.

### `layout` / `drawer` file formats (on-disk)
- **`layout`** — one line per panel cell: `{buttontype} {app|NOAPP} {drawer|NODRAWER}`; special line `workspacebuttons` inserts the pager block. Backed up to `layout.backup` on save.
- **drawer file** (`drawers/DrawerN`) — one `.desktop` path per line; the app-manager entry (`noSave`) is never written.
**Citation:** `scripts/cdepanel.py:573-622, 675-708`; `scripts/Drawer.py:52-67, 130-149`.

### `install-target` (`Installer`)
Fields: `src_dir`, `home`, `themedir`, `themelink` (`cdetheme1`), `configdir` (`~/.config/CdePanel`), `applicationsdir`, `hicolor_icons`, `nscde_icons`, `force`; globals `VERSION`, `ARCH`, `IS_ARM`, `IS_TERMUX`.
**Citation:** `legacy/cde/install.py:24-42`. See PANEL-48/50.

---

## Notes for the rewrite

- **`Colorset` and `opts` are the two entities worth formalizing first** — everything else derives from them. Both are currently untyped (module globals / attribute bags); a typed model (dataclass / pydantic) would make the color-derivation math testable in isolation and let a golden-master harness assert on `colorshash` directly.
- The **index-0-unused** convention on the `bg/fg/bs/ts/sel` lists is a legacy 1-based-indexing artifact; drop it and use 0..7 in the rewrite.
- **Two `.desktop` representations** (`dtItem` vs `DrawerEntry1`) model the same file for different phases — candidates to unify.
- Colors flow through **three encodings**: 24-bit `#rrggbb` (palette input / final output) → 48-bit `#rrrrggggbbbb` (`encode16bpp`, internal) → int RGB channels 0–65535 (`bbpToRGB`, for math) → back to hex. Keep this pipeline explicit and clamped (COLOR-9 has no upper clamp today — defect-adjacent).
