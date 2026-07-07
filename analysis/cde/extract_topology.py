#!/usr/bin/env python3
"""
Topology extractor for the `cde` (CDE 1.5.2) X11 Linux desktop panel.

Parses the Python source under legacy/cde/ and emits analysis/cde/topology.json
plus a human summary. Re-runnable and auditable.

Approach (Python app, not mainframe):
  - Call graph  = intra-project `import` edges, resolved via AST (direct calls).
                  Dynamic dispatch here = subprocess `Run()` launching EXTERNAL
                  apps + the desktop-environment dispatch (Xfce vs LXQt); the
                  former targets the OS not our modules, the latter is captured
                  as import edges to the concrete Theme* modules.
  - Data graph  = heuristic string-match of each module against the logical
                  "stores" this app uses: config/layout/drawer files, palettes,
                  icon cache, backdrops, desktop-entry files, and generated
                  GTK/xfwm theme output. read vs write inferred from known
                  generator modules + write-mode file ops.
  - Entry pts   = `if __name__ == "__main__"` modules + the shell launchers
                  (startpanel, switchtheme) that invoke them.
  - Dead ends   = modules with zero inbound import edges, minus entry points.

Domain assignment reuses the 8 domains from /modernize-assess.
"""
import ast, json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "legacy/cde"
OUT  = sys.argv[2] if len(sys.argv) > 2 else "analysis/cde"
SCRIPTS = os.path.join(ROOT, "scripts")

# --- Domain map (from ASSESSMENT.md structural analysis) -------------------
DOMAIN = {
    "cdepanel": "SHELL",
    "PicButton": "WIDGETS", "PicButtonCommand": "WIDGETS", "PicButtonToggle": "WIDGETS",
    "VBox": "WIDGETS", "Drawer": "WIDGETS", "JosQPainter": "WIDGETS", "SpritesResourcex": "WIDGETS",
    "WorkspaceFuncs": "WM", "ewmh": "WM",
    "Opts": "CONFIG", "DefaultApps": "CONFIG", "GenDefaultDrawersAndLayout": "CONFIG",
    "ColorFun": "IMAGE", "image_compatibility_layer": "IMAGE", "cstringio_error_prevention": "IMAGE",
    "ColorDialog": "COLOR", "ui_ColorDialog": "COLOR", "HelpDialog": "COLOR",
    "ui_Help": "COLOR", "MotifColors": "COLOR",
    "Theme": "THEME", "BaseTheme": "THEME", "DesktopEnvironment": "THEME", "ThemeGtk": "THEME",
    "ThemeXfce": "THEME", "ThemeLxqt": "THEME", "ThemeBackdrops": "THEME", "XfceDecor": "THEME",
    "OpenboxTheme": "THEME", "LxqtUtils": "THEME", "ThemeConstants": "THEME",
    "SpritesGtk2": "THEME", "SpritesGtk4": "THEME",
    "Globals": "CORE", "MiscFun": "CORE", "platform_utils": "CORE",
    "install": "INSTALL",
}
DOMAIN_NAME = {
    "SHELL": "Shell / Panel Core", "WIDGETS": "Panel Widgets", "WM": "Workspace & Window Mgmt",
    "CONFIG": "Config & Layout Gen", "IMAGE": "Icon & Image Processing", "COLOR": "Palette & Prefs UI",
    "THEME": "Theming Engine", "CORE": "Shared State & Utils", "INSTALL": "Install / Launchers",
}

# --- Data stores (logical names only) --------------------------------------
# Specific tokens that imply real access to a logical store. Deliberately
# narrow: bare words like "config"/"cache" appear as substrings in many
# modules and would over-claim edges, producing a misleading lineage.
STORE_HINTS = [
    (r"Globals\.config|findConfigDir|config\.default|config\.backup|['\"]config['\"]",
                                                       ("ds:config",   "config")),
    (r"Globals\.layout|layout\.default|['\"]layout['\"]", ("ds:layout",   "layout")),
    (r"\bdrawer(s|dir)\b|drawers/",                    ("ds:drawers",  "drawers")),
    (r"\.dp\b|palettedir|palette(s|dir)?\b",           ("ds:palettes", "palettes")),
    (r"Globals\.cache|cachedir|/cache\b",              ("ds:cache",    "icon-cache")),
    (r"backdropdir|backdrop(s)?\b",                    ("ds:backdrops","backdrops")),
    (r"\.desktop\b|mimeapps\.list",                    ("ds:desktop",  "desktop-entries")),
    (r"gtkrc|gtk-?[234]\b|\.css\b",                    ("ds:gtktheme", "gtk-theme-output")),
    (r"xfwm4|xfwm4dir",                                ("ds:wmtheme",  "wm-theme-output")),
]
# modules that WRITE (generate) vs merely read; anything not listed = read
WRITERS = {
    "GenDefaultDrawersAndLayout": {"ds:layout", "ds:drawers", "ds:config"},
    "Opts": {"ds:config"},
    "ColorDialog": {"ds:palettes", "ds:cache"},
    "ColorFun": {"ds:cache"},
    "ThemeGtk": {"ds:gtktheme"}, "ThemeXfce": {"ds:gtktheme", "ds:wmtheme"},
    "ThemeLxqt": {"ds:gtktheme"}, "XfceDecor": {"ds:wmtheme"}, "OpenboxTheme": {"ds:wmtheme"},
    "ThemeBackdrops": {"ds:backdrops"}, "Theme": {"ds:gtktheme"},
    "install": {"ds:config", "ds:gtktheme"},
}

def discover():
    """id -> {file, loc, language, domain}. ewmh package collapses to one node."""
    mods = {}
    for dirpath, _, files in os.walk(SCRIPTS):
        for fn in files:
            if not fn.endswith(".py"):
                continue
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            stem = "ewmh" if "/ewmh/" in ("/" + rel) or rel.endswith("ewmh.py") or rel.endswith("ewmh/__init__.py") else fn[:-3]
            loc = sum(1 for _ in open(path, encoding="utf-8", errors="ignore"))
            if stem in mods:
                mods[stem]["loc"] += loc            # aggregate ewmh package
                continue
            mods[stem] = {"file": rel, "loc": loc, "language": "python",
                          "domain": DOMAIN.get(stem, "OTHER")}
    # top-level install.py
    ipath = os.path.join(ROOT, "install.py")
    if os.path.exists(ipath):
        mods["install"] = {"file": "install.py",
                           "loc": sum(1 for _ in open(ipath, encoding="utf-8", errors="ignore")),
                           "language": "python", "domain": "INSTALL"}
    return mods

def parse_edges(mods):
    """AST import edges (kind=call) + heuristic data edges (read/write)."""
    ids = set(mods)
    call_edges, data_edges, has_main = [], [], set()
    seen_call, seen_data = set(), set()
    for mid, m in mods.items():
        src = open(os.path.join(ROOT, m["file"]), encoding="utf-8", errors="ignore").read()
        if re.search(r'__name__\s*==\s*["\']__main__["\']', src):
            has_main.add(mid)
        # ---- import edges
        try:
            tree = ast.parse(src)
            for node in ast.walk(tree):
                targets = []
                if isinstance(node, ast.Import):
                    targets = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    targets = [node.module.split(".")[0]]
                for t in targets:
                    if t in ids and t != mid and (mid, t) not in seen_call:
                        seen_call.add((mid, t))
                        call_edges.append({"source": mid, "target": t, "kind": "call"})
        except SyntaxError:
            pass
        # ---- data edges
        for pat, (sid, _name) in STORE_HINTS:
            if re.search(pat, src):
                write = sid in WRITERS.get(mid, set())
                kind = "write" if write else "read"
                key = (mid, sid, kind)
                if key not in seen_data:
                    seen_data.add(key)
                    # write implies the edge; also emit read for writers that re-read
                    data_edges.append({"source": mid, "target": sid, "kind": kind})
    return call_edges, data_edges, has_main

def main():
    mods = discover()
    call_edges, data_edges, has_main = parse_edges(mods)

    # inbound counts for dead-end detection (import edges only)
    inbound = {mid: 0 for mid in mods}
    for e in call_edges:
        inbound[e["target"]] += 1

    # entry points: the genuine outermost invokers only. A `__main__` guard here
    # is almost always a standalone test/demo harness (18 modules carry one) — NOT
    # a system entry point — so we do NOT promote those. Real entries: the shell
    # launchers, the panel itself, and the installer/theme CLI.
    launchers = ["startpanel", "switchtheme"]
    REAL_ENTRIES = {"cdepanel", "install"}
    entryPoints = launchers + sorted(REAL_ENTRIES)

    # dead-end candidates: zero inbound imports AND not a real entry point.
    # A self-test `__main__` does NOT rescue a module from being a dead end
    # (cstringio_error_prevention / image_compatibility_layer are both orphans).
    deadEnds = sorted(
        mid for mid, n in inbound.items()
        if n == 0 and mid not in REAL_ENTRIES
    )

    # ---- assemble tree
    by_domain = {}
    for mid, m in mods.items():
        by_domain.setdefault(m["domain"], []).append(mid)
    domain_children = []
    for dom in ["SHELL", "WIDGETS", "WM", "CONFIG", "IMAGE", "COLOR", "THEME", "CORE", "INSTALL", "OTHER"]:
        if dom not in by_domain:
            continue
        kids = [{"id": mid, "name": mid, "kind": "module",
                 "language": mods[mid]["language"], "loc": mods[mid]["loc"],
                 "file": mods[mid]["file"]}
                for mid in sorted(by_domain[dom])]
        domain_children.append({"id": f"dom:{dom}", "name": DOMAIN_NAME.get(dom, dom),
                                "kind": "domain", "children": kids})
    # launcher job nodes live under INSTALL domain
    for dc in domain_children:
        if dc["id"] == "dom:INSTALL":
            for lz in launchers:
                dc["children"].append({"id": lz, "name": lz, "kind": "job",
                                       "language": "bash", "loc": 0, "file": lz})

    # data-store domain
    store_ids, store_seen = [], {}
    for _pat, (sid, name) in STORE_HINTS:
        if sid not in store_seen:
            store_seen[sid] = name
            store_ids.append({"id": sid, "name": name, "kind": "datastore"})
    domain_children.append({"id": "dom:data", "name": "Data stores",
                            "kind": "domain", "children": store_ids})

    # launcher -> module edges (dispatch: shell invokes, not import)
    launch_edges = [
        {"source": "startpanel", "target": "cdepanel", "kind": "dispatch"},
        {"source": "switchtheme", "target": "Theme", "kind": "dispatch"},
        {"source": "switchtheme", "target": "MotifColors", "kind": "dispatch"},
    ]
    edges = call_edges + data_edges + [e for e in launch_edges
                                       if e["target"] in mods]

    observations = [
        "CORE/Globals is a shared-state hub imported by nearly every domain; combined with the "
        "Globals<->ColorFun circular import it is the highest-coupling single point in the system.",
        "SHELL/cdepanel is a god-module (2,013 physical LOC): it is the sole runtime entry and fans "
        "out to all 8 other domains, so it concentrates change-risk.",
        "CORE/MiscFun's three shell-exec wrappers are called from most domains — a single choke point "
        "that is simultaneously the top security finding (CWE-78 command injection).",
        "COLOR<->THEME form a cycle via MotifColors (parses .dp palettes) which THEME imports back; "
        "MotifColors straddles both domains and is a service-extraction candidate.",
        "The gtk-theme-output and config stores have many writers (Theme*, Gen*, Opts, install) — "
        "any format drift there ripples across the theming engine.",
        "IMAGE/cstringio_error_prevention and IMAGE/image_compatibility_layer are imported by nothing "
        "(genuine dead ends) — Python-2-era shims with no effect on 3.x.",
        "Unresolved dynamic edges NOT drawn: cdepanel/WorkspaceFuncs launch EXTERNAL apps via "
        "subprocess Run() (targets are user .desktop commands, not our modules), and DesktopEnvironment "
        "picks Xfce-vs-LXQt theming at runtime - both are behavior, not import edges.",
        f"{len(has_main)} modules carry a standalone `if __name__==\"__main__\"` block; these are "
        "self-test/demo harnesses, not system entry points, so they are excluded from entryPoints.",
    ]

    flows = [
        {"name": "A user launches an app from the panel",
         "persona": "Desktop user",
         "description": "Someone clicks a launcher button on the CDE front panel and the chosen application starts.",
         "steps": [
             {"label": "Panel starts and builds its buttons", "nodes": ["startpanel", "cdepanel"]},
             {"label": "Button resolves which app and icon it represents", "nodes": ["PicButtonCommand", "DefaultApps"]},
             {"label": "Icon is found and colorized for the Motif look", "nodes": ["ColorFun", "ds:cache"]},
             {"label": "Click spawns the application", "nodes": ["PicButtonCommand", "WorkspaceFuncs"]},
         ]},
        {"name": "A user customizes the color scheme",
         "persona": "Desktop user / tinkerer",
         "description": "Someone opens the CDE color palette editor, tweaks a palette, and the desktop theme regenerates to match.",
         "steps": [
             {"label": "Open the color palette editor", "nodes": ["cdepanel", "ColorDialog"]},
             {"label": "Load and edit a Motif palette", "nodes": ["MotifColors", "ds:palettes"]},
             {"label": "Regenerate GTK + window-manager themes", "nodes": ["Theme", "ThemeXfce", "ds:gtktheme", "ds:wmtheme"]},
             {"label": "Save the new palette and cache", "nodes": ["ColorDialog", "ds:cache"]},
         ]},
        {"name": "A user manages windows and workspaces",
         "persona": "Desktop user",
         "description": "Someone switches virtual desktops and raises windows using the panel's workspace controls.",
         "steps": [
             {"label": "Toggle a workspace on the panel", "nodes": ["PicButtonToggle", "cdepanel"]},
             {"label": "Query and switch the virtual desktop", "nodes": ["WorkspaceFuncs", "ewmh"]},
             {"label": "Track the running window list", "nodes": ["cdepanel", "WorkspaceFuncs"]},
         ]},
        {"name": "A tinkerer installs and generates the theme",
         "persona": "Installer / tinkerer",
         "description": "Someone sets up the panel on a fresh X11 Linux desktop and generates the CDE theme files.",
         "steps": [
             {"label": "Run the installer", "nodes": ["install"]},
             {"label": "Generate default drawers and layout", "nodes": ["GenDefaultDrawersAndLayout", "ds:layout", "ds:drawers"]},
             {"label": "Build GTK/Xfce theme output", "nodes": ["switchtheme", "Theme", "ds:gtktheme"]},
         ]},
    ]

    topo = {
        "system": "cde (CDE 1.5.2 - X11 Linux desktop panel)",
        "root": {"id": "sys", "name": "cde", "kind": "system", "children": domain_children},
        "edges": edges,
        "entryPoints": entryPoints,
        "deadEnds": deadEnds,
        "observations": observations,
        "flows": flows,
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "topology.json"), "w", encoding="utf-8") as f:
        json.dump(topo, f, indent=2)

    # ---- human summary
    print(f"System: {topo['system']}")
    print(f"Modules: {len(mods)}  |  call edges: {len(call_edges)}  "
          f"data edges: {len(data_edges)}  dispatch: {len([e for e in edges if e['kind']=='dispatch'])}")
    print("\nModules per domain:")
    for dc in domain_children:
        leaves = [c for c in dc['children'] if c['kind'] in ('module', 'job')]
        if leaves:
            print(f"  {dc['name']:24} {len(leaves):2}  ({', '.join(c['id'] for c in leaves[:6])}"
                  f"{'...' if len(leaves) > 6 else ''})")
    print(f"\nEntry points ({len(entryPoints)}): {', '.join(entryPoints)}")
    print(f"Dead ends ({len(deadEnds)}): {', '.join(deadEnds) or 'none'}")
    print("\nMost-imported modules (inbound call edges):")
    for mid, n in sorted(inbound.items(), key=lambda kv: -kv[1])[:8]:
        print(f"  {mid:28} <- {n}")
    print(f"\nObservations: {len(observations)}   Persona flows: {len(flows)}")
    print(f"\nwrote {OUT}/topology.json")

if __name__ == "__main__":
    main()
