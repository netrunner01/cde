"""
Unit tests for DefaultApps._has_exec hardening.

_has_exec used to return True whenever a .desktop file merely had a non-empty
Exec= line. That let it accept "installed but broken" leftovers — e.g. a
firefox.desktop whose package was removed but whose .desktop file lingered —
which is exactly the "browser button does nothing" failure that started this.

The hardened version honors the freedesktop Desktop Entry Spec:
  - Hidden=true  -> entry is treated as deleted
  - TryExec=     -> named binary must resolve
  - Exec=        -> its program (argv[0]) must resolve on $PATH / on disk
  - keys are read from the [Desktop Entry] group only

These tests are pure stdlib (no PyQt/PIL/xlib), so they RUN on any host,
including the Windows dev box. shutil.which is monkeypatched to a controllable
set of "installed" programs so the result never depends on what is really
installed on the test machine.

Run: pytest tests/test_has_exec.py -v
"""
from __future__ import annotations

import os
import sys

import pytest

LEGACY_SCRIPTS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "legacy", "cde", "scripts")
)
if LEGACY_SCRIPTS not in sys.path:
    sys.path.insert(0, LEGACY_SCRIPTS)

import DefaultApps  # noqa: E402  (stdlib-only import; safe on any host)


# Programs the fake `which` treats as installed (bare names and absolute paths).
INSTALLED = {
    "goodbrowser",
    "sh",
    "/opt/my app/run",
    "/usr/bin/realprog",
}


@pytest.fixture(autouse=True)
def fake_which(monkeypatch):
    """Make shutil.which deterministic: only names in INSTALLED resolve.
    Mirrors shutil.which for our purposes (bare name -> PATH lookup, path ->
    direct check); _program_installed only cares whether it returns non-None."""
    monkeypatch.setattr(
        DefaultApps.shutil, "which",
        lambda cmd, *a, **k: cmd if cmd in INSTALLED else None,
    )


def _write(tmp_path, body):
    p = tmp_path / "app.desktop"
    p.write_text(body, encoding="utf-8")
    return str(p)


def test_valid_entry_with_installed_exec(tmp_path):
    path = _write(tmp_path, "[Desktop Entry]\nType=Application\nExec=goodbrowser %u\n")
    assert DefaultApps._has_exec(path) is True


def test_exec_program_not_installed_is_rejected(tmp_path):
    # The core bug: leftover .desktop whose binary is gone.
    path = _write(tmp_path, "[Desktop Entry]\nExec=firefox %u\n")
    assert DefaultApps._has_exec(path) is False


def test_hidden_true_is_rejected(tmp_path):
    path = _write(tmp_path, "[Desktop Entry]\nExec=goodbrowser %u\nHidden=true\n")
    assert DefaultApps._has_exec(path) is False


def test_hidden_false_is_kept(tmp_path):
    path = _write(tmp_path, "[Desktop Entry]\nExec=goodbrowser\nHidden=false\n")
    assert DefaultApps._has_exec(path) is True


def test_tryexec_missing_binary_is_rejected(tmp_path):
    # Exec is fine but TryExec names an uninstalled probe binary.
    path = _write(tmp_path, "[Desktop Entry]\nTryExec=not-installed\nExec=goodbrowser\n")
    assert DefaultApps._has_exec(path) is False


def test_tryexec_installed_binary_is_kept(tmp_path):
    path = _write(tmp_path, "[Desktop Entry]\nTryExec=sh\nExec=goodbrowser\n")
    assert DefaultApps._has_exec(path) is True


def test_no_exec_is_rejected(tmp_path):
    path = _write(tmp_path, "[Desktop Entry]\nType=Application\nName=No Exec\n")
    assert DefaultApps._has_exec(path) is False


def test_missing_file_is_rejected(tmp_path):
    assert DefaultApps._has_exec(str(tmp_path / "nope.desktop")) is False


def test_action_group_exec_is_ignored(tmp_path):
    # Only the [Desktop Entry] Exec counts. Here the entry has no Exec and an
    # action group provides one -> must be rejected (entry itself isn't runnable).
    body = (
        "[Desktop Entry]\nType=Application\nName=Only actions\n"
        "Actions=New\n\n"
        "[Desktop Action New]\nName=New\nExec=goodbrowser\n"
    )
    path = _write(tmp_path, body)
    assert DefaultApps._has_exec(path) is False


def test_entry_exec_wins_over_action_exec(tmp_path):
    # Entry Exec is installed; a later action's Exec is not -> still True.
    body = (
        "[Desktop Entry]\nExec=goodbrowser\nActions=New\n\n"
        "[Desktop Action New]\nExec=not-installed\n"
    )
    path = _write(tmp_path, body)
    assert DefaultApps._has_exec(path) is True


def test_quoted_exec_path_with_spaces(tmp_path):
    path = _write(tmp_path, '[Desktop Entry]\nExec="/opt/my app/run" %F\n')
    assert DefaultApps._has_exec(path) is True


def test_absolute_exec_path(tmp_path):
    path = _write(tmp_path, "[Desktop Entry]\nExec=/usr/bin/realprog\n")
    assert DefaultApps._has_exec(path) is True
