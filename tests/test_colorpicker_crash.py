"""Phase 3 regression: the ColorPicker no longer uses the PyQt4 signal APIs
that crashed it on open under PyQt5.

Root cause (ASSESSMENT.md finding #1, ColorDialog.py:30-36 pre-fix): the
`ColorPicker.__init__` called the old-style `self.connect(self,
QtCore.SIGNAL('mouseReleased'), self.testFun)`, and `mouseReleaseEvent` called
`self.emit(QtCore.SIGNAL('mouseReleased'))`. `QObject.connect`, `QtCore.SIGNAL`
and `self.emit` were all removed in PyQt5, so *constructing* the picker raised
`AttributeError` before the dialog could show.

Two layers, matching the split used elsewhere in this suite:
  * SOURCE GUARD (runs anywhere, incl. this Windows box) - the removed-in-PyQt5
    old-style signal calls must not reappear in the ColorPicker class.
  * CONSTRUCT SMOKE (needs PyQt5 + a display) - importing and constructing
    ColorPicker must not raise. Skipped where PyQt5 is unavailable; meant to run
    on the X11 host during UAT (brief Phase 3 exit: "picker opens without error").
"""
import ast
import os
import sys

import pytest

SCRIPTS = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "legacy", "cde", "scripts")
)
SRC = os.path.join(SCRIPTS, "ColorDialog.py")


def _colorpicker_node() -> ast.ClassDef:
    tree = ast.parse(open(SRC, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == "ColorPicker":
            return node
    raise AssertionError("ColorPicker class not found in ColorDialog.py")


def test_colorpicker_has_no_pyqt4_signal_apis():
    """SOURCE GUARD: the crash cannot regress silently.

    Walks the AST (so comments/docstrings that *describe* the old code don't
    count) for the removed-in-PyQt5 old-style signal calls: any ``*.SIGNAL``
    attribute, or ``self.connect(...)`` / ``self.emit(...)`` calls.
    """
    offenders = []
    for n in ast.walk(_colorpicker_node()):
        if isinstance(n, ast.Attribute) and n.attr == "SIGNAL":
            offenders.append("QtCore.SIGNAL")
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and isinstance(n.func.value, ast.Name)
            and n.func.value.id == "self"
            and n.func.attr in ("connect", "emit")
        ):
            offenders.append(f"self.{n.func.attr}()")
    assert not offenders, (
        f"ColorPicker still uses PyQt4 signal API(s) {offenders} that were "
        "removed in PyQt5 and crash the picker on open"
    )


def test_colorpicker_constructs_under_pyqt5():
    """CONSTRUCT SMOKE: constructing ColorPicker must not raise.

    Skipped where PyQt5 (and the app's Qt deps) are unavailable, e.g. the
    Windows dev box. Run this on the X11 host in the app virtualenv.
    """
    pytest.importorskip("PyQt5")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    if SCRIPTS not in sys.path:
        sys.path.insert(0, SCRIPTS)
    try:
        from PyQt5 import QtGui, QtWidgets
        import ColorDialog
    except ImportError as exc:
        pytest.skip(f"app Qt deps not importable here: {exc}")

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    # Pre-fix this raised AttributeError inside __init__ (QtCore.SIGNAL gone).
    picker = ColorDialog.ColorPicker(QtGui.QColor("#3a6ea5"))
    assert picker is not None
    picker.close()
