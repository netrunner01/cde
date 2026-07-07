"""
Phase 2 security tests — prove the shell=True injection class is closed.

These exercise the new MiscFun argv helpers directly (stdlib-only, so they run
on any host) and demonstrate the core property: a shell metacharacter payload
passed as an argv element reaches the child process LITERALLY and is never
interpreted by a shell.

Run: pytest tests/test_subprocess_hardening.py -v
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

import MiscFun  # noqa: E402  (stdlib-only module, imports anywhere)


def test_old_string_contract_is_rejected():
    """The three wrappers used to accept a shell string. They must now refuse a
    str loudly, so no caller silently reintroduces shell word-splitting."""
    for fn in (MiscFun.run_capture, MiscFun.run_capture_oe, MiscFun.run_bg):
        with pytest.raises(TypeError):
            fn("echo hi ; rm -rf /")


def test_old_wrapper_names_are_gone():
    for name in ("execWSysLibsStdO", "execWSysLibsNonBlckStdOE", "execWSysLibNonBlock"):
        assert not hasattr(MiscFun, name), f"{name} should have been removed"


def test_run_capture_executes_argv():
    out = MiscFun.run_capture([sys.executable, "-c", "print('phase2-ok')"])
    assert "phase2-ok" in out


def test_run_capture_oe_tolerates_missing_executable():
    """A missing binary must return ('', <err>), not raise — preserving the
    tolerance callers like cmdExists/convertVersion relied on."""
    stdout, stderr = MiscFun.run_capture_oe(["this-command-does-not-exist-xyz", "--version"])
    assert stdout == ""
    assert stderr  # some error text


def test_metacharacter_payload_is_passed_literally():
    """THE injection proof: a payload full of shell metacharacters is delivered
    to the child as ONE literal argv element. Under the old shell=True form the
    `;` / `$(...)` / backticks would have been interpreted by /bin/sh."""
    payload = "; rm -rf / && echo pwned $(whoami) `id`"
    # Child prints how many argv it got and the raw value of argv[1].
    out = MiscFun.run_capture([
        sys.executable, "-c",
        "import sys; print(len(sys.argv)); print(sys.argv[1])",
        payload,
    ])
    lines = out.splitlines()
    assert lines[0] == "2", "payload must be exactly one argv element (no shell splitting)"
    assert lines[1] == payload, "payload must arrive byte-for-byte, uninterpreted"


def test_run_bg_returns_process_for_valid_command_and_blank_for_missing():
    p = MiscFun.run_bg([sys.executable, "-c", "pass"])
    assert p != "" and hasattr(p, "communicate")
    p.communicate()
    assert MiscFun.run_bg(["this-command-does-not-exist-xyz"]) == ""


def test_find_name_prefix_treats_untrusted_name_literally(tmp_path):
    """SEC-004: the ColorFun icon search takes an untrusted .desktop Icon= value.
    _find_name_prefix must treat a malicious name as a literal filename prefix
    (matching nothing here), never as a shell command. ColorFun imports the GUI
    stack at load, so exercise the real function only when that's importable."""
    try:
        import ColorFun
        find = ColorFun._find_name_prefix
    except Exception:
        pytest.skip("ColorFun GUI deps not importable here; covered by source review")

    (tmp_path / "firefox.png").write_text("x")
    evil = "firefox; touch /tmp/pwned"
    assert find(str(tmp_path), evil) == []          # no literal match, no execution
    assert find(str(tmp_path), "firefox") == [str(tmp_path / "firefox.png")]
