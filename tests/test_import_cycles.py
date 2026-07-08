"""
Phase 4 structural test — the legacy `scripts/` package must have NO circular
imports, and `Globals` must stay a dependency-free leaf.

Background: `Globals.py` used to open with `from ColorFun import *`, which formed
a `Globals <-> ColorFun` import cycle (and, transitively through Globals, a
color<->theme cycle). Globals references nothing from ColorFun, so that line was
removed in Phase 4. These tests lock that in so no one reintroduces the cycle.

Two layers:
  * A STATIC check (AST only, zero third-party deps) that runs on any host,
    including this Windows box where PyQt5/Xlib/PIL are absent. This is the
    authoritative "no import cycles" assertion.
  * A RUNTIME import-order-independence check that actually imports the modules
    in both orders. It needs the real heavy deps, so it SKIPS unless they are
    installed (i.e. it runs on the provisioned Linux/X11 host).

Run: pytest tests/test_import_cycles.py -v
"""
from __future__ import annotations

import ast
import os
import subprocess
import sys

import pytest

LEGACY_SCRIPTS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "legacy", "cde", "scripts")
)


# --------------------------------------------------------------------------- #
# Static import-graph analysis (no imports executed — safe on any host)
# --------------------------------------------------------------------------- #
def _local_modules() -> set[str]:
    return {f[:-3] for f in os.listdir(LEGACY_SCRIPTS) if f.endswith(".py")}


def _build_edges() -> dict[str, set[str]]:
    """Map module -> set of local modules it imports at any level (top-level or
    nested). We include nested imports because a cycle can hide inside a
    function too; for the leaf assertions below we only care that the edge
    exists somewhere."""
    local = _local_modules()
    edges: dict[str, set[str]] = {m: set() for m in local}
    for m in local:
        with open(os.path.join(LEGACY_SCRIPTS, m + ".py"), encoding="utf-8",
                  errors="replace") as fh:
            tree = ast.parse(fh.read(), filename=m + ".py")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in local and top != m:
                        edges[m].add(top)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                top = node.module.split(".")[0]
                if top in local and top != m:
                    edges[m].add(top)
    return edges


def _find_cycles(edges: dict[str, set[str]]) -> list[list[str]]:
    cycles: list[list[str]] = []
    seen: set[tuple[str, ...]] = set()

    def dfs(start: str, node: str, path: list[str]) -> None:
        for nxt in sorted(edges[node]):
            if nxt == start:
                key = tuple(sorted(set(path)))
                if key not in seen:
                    seen.add(key)
                    cycles.append(path + [start])
            elif nxt not in path:
                dfs(start, nxt, path + [nxt])

    for m in sorted(edges):
        dfs(m, m, [m])
    return cycles


def test_no_local_import_cycles():
    """The whole legacy scripts package must be free of import cycles."""
    cycles = _find_cycles(_build_edges())
    assert cycles == [], "import cycle(s) reintroduced:\n" + "\n".join(
        "  " + " -> ".join(c) for c in cycles
    )


def test_globals_is_a_leaf():
    """`Globals` holds shared constants/state; it must import NO local module.
    (The removed `from ColorFun import *` was its only local edge and the whole
    cause of the color<->theme cycle.)"""
    edges = _build_edges()
    assert edges["Globals"] == set(), (
        f"Globals should import no local modules, has: {sorted(edges['Globals'])}"
    )


def test_colorfun_does_not_depend_on_globals_reexport():
    """Specific regression guard: Globals must not pull ColorFun in."""
    edges = _build_edges()
    assert "ColorFun" not in edges["Globals"]


# --------------------------------------------------------------------------- #
# Runtime import-order-independence (needs real deps -> skips off a full host)
# --------------------------------------------------------------------------- #
def _can_import(mod: str) -> bool:
    r = subprocess.run(
        [sys.executable, "-c", f"import {mod}"],
        cwd=LEGACY_SCRIPTS, capture_output=True, text=True,
    )
    return r.returncode == 0


@pytest.mark.parametrize("order", [("Globals", "ColorFun"), ("ColorFun", "Globals")])
def test_import_order_independence(order):
    """Importing the two ex-cyclic modules in EITHER order must succeed in a
    fresh interpreter. Skips on hosts lacking the heavy Qt/PIL/xdg deps."""
    # Gate on the HEAVY module (ColorFun pulls PIL/PyQt5/xdg). Globals is now a
    # dependency-free leaf, so it imports even on Windows — gating on it would
    # wrongly try to run the check where ColorFun can't load.
    if not _can_import("ColorFun"):
        pytest.skip("legacy Qt/PIL/xdg deps not importable on this host (expected on Windows)")
    a, b = order
    r = subprocess.run(
        [sys.executable, "-c", f"import {a}; import {b}"],
        cwd=LEGACY_SCRIPTS, capture_output=True, text=True,
    )
    assert r.returncode == 0, (
        f"import {a}; import {b} failed:\n{r.stderr}"
    )
