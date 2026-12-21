"""How Sellbird starts the Antigravity CLI (``agy``) in headless print mode.

Every brain call runs ``agy --print --output-format json`` in a fresh, empty
temporary working directory outside the checkout with slash commands/skills
disabled and the terminal sandbox enabled. The prompt travels on stdin so it
never appears in argv (``ps``) or hits Windows command-line length limits.

Before any prompt is sent, ``agy --help`` must list the required flags
(``--print``, ``--output-format``, ``--disable-slash-commands``); if any is
missing, Sellbird refuses to run the call rather than falling back to an
unisolated invocation.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path

REQUIRED_FLAGS = (
    "--print",
    "--output-format",
    "--disable-slash-commands",
)

SUPPORTED_EFFORTS = ("low", "medium", "high")

# Inherited variables that tie a subprocess to an enclosing shell/workspace.
STRIPPED_ENV = (
    "OLDPWD",
)

HELP_TIMEOUT_SECONDS = 90

INSTALL_HINT = (
    "Install the Antigravity CLI (`agy`) and run `agy` once to sign in."
)

_capable: dict[tuple, bool] = {}
_capable_lock = threading.Lock()
_PLATFORM = sys.platform


class AgyRuntimeError(Exception):
    """The Antigravity CLI can't be used until the operator acts."""

    def __init__(self, message: str, kind: str = "setup"):
        super().__init__(message)
        self.kind = kind


def find_agy(env: dict | None = None) -> str | None:
    """Full path of the ``agy`` executable on PATH."""
    path = (env if env is not None else os.environ).get("PATH")
    found = shutil.which("agy", path=path)
    if not found:
        return None
    if _PLATFORM == "win32" and found.lower().endswith((".cmd", ".bat")):
        raise AgyRuntimeError(
            f"Found a shell shim ({found}) instead of the native agy.exe binary. "
            f"Sellbird runs agy directly so flags are not re-parsed by cmd.exe. "
            f"{INSTALL_HINT}"
        )
    return found


def runtime_env(cwd: str, base: dict | None = None) -> dict:
    """The child's environment: the operator's login/proxy vars, clean PWD."""
    env = dict(os.environ if base is None else base)
    for key in STRIPPED_ENV:
        env.pop(key, None)
    env["PWD"] = cwd
    return env


def build_command(
    executable: str,
    model: str = "",
    effort: str = "",
    session_id: str | None = None,
    timeout_seconds: float | None = None,
    help_text: str = "",
    prompt: str = "",
) -> list[str]:
    """argv for one isolated, headless, print-mode ``agy`` call.

    ``agy`` 1.6+ requires ``--output-format`` to appear before ``--print`` and
    expects the prompt attached as ``--print=<prompt>``.
    """
    cmd = [
        executable,
        "--output-format", "json",
        "--disable-slash-commands",
    ]
    if not help_text or re.search(r"(?<![\w-])--sandbox(?![\w-])", help_text):
        cmd += ["--sandbox"]
    if timeout_seconds and timeout_seconds > 0:
        if not help_text or re.search(r"(?<![\w-])--print-timeout(?![\w-])", help_text):
            cmd += ["--print-timeout", f"{max(1, int(timeout_seconds))}s"]
    if model:
        cmd += ["--model", model]
    if effort and effort in SUPPORTED_EFFORTS:
        if not help_text or re.search(r"(?<![\w-])--effort(?![\w-])", help_text):
            cmd += ["--effort", effort]
    cmd += [f"--print={prompt}" if prompt else "--print"]
    return cmd


@contextmanager
def isolated_cwd():
    """A fresh empty directory outside the checkout, removed afterwards."""
    with tempfile.TemporaryDirectory(prefix="sellbird-agy-",
                                     ignore_cleanup_errors=True) as tmp:
        yield str(Path(tmp).resolve())


def _fingerprint(executable: str) -> tuple:
    real = os.path.realpath(executable)
    try:
        st = os.stat(real)
        return (real, st.st_mtime_ns, st.st_size)
    except OSError:
        return (real, None, None)


def fingerprint(env: dict | None = None) -> tuple:
    """Changes when the installed CLI changes (used to re-check a pause)."""
    try:
        exe = find_agy(env)
    except AgyRuntimeError:
        exe = None
    return _fingerprint(exe) if exe else ("", None, None)


def _probe_help(executable: str) -> str:
    """``agy --help`` output (no login, no model call)."""
    with isolated_cwd() as cwd:
        out = subprocess.run(
            [executable, "--help"],
            cwd=cwd, env=runtime_env(cwd), stdin=subprocess.DEVNULL,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=HELP_TIMEOUT_SECONDS,
        )
    # Note: Go's flag package may print help to stderr and exit 0 or 2 on --help.
    text = (out.stdout or "") + (out.stderr or "")
    if out.returncode not in (0, 2) or not text.strip():
        out.check_returncode()
    return text


def missing_flags(help_text: str) -> list[str]:
    return [f for f in REQUIRED_FLAGS
            if not re.search(rf"(?<![\w-]){re.escape(f)}(?![\w-])", help_text)]


def check_cli(env: dict | None = None) -> str:
    """Path of an ``agy`` CLI that supports print/JSON/isolation flags."""
    exe = find_agy(env)
    if not exe:
        raise AgyRuntimeError(f"Antigravity CLI (`agy`) not found on PATH. {INSTALL_HINT}")
    key = _fingerprint(exe)
    with _capable_lock:
        if _capable.get(key):
            return exe
    try:
        help_text = _probe_help(exe)
    except (OSError, subprocess.SubprocessError) as e:
        raise AgyRuntimeError(
            f"Could not run '{exe} --help' to check the Antigravity CLI ({type(e).__name__})."
        ) from e
    missing = missing_flags(help_text)
    if missing:
        raise AgyRuntimeError(
            f"This Antigravity CLI ({exe}) lacks {', '.join(missing)}, which Sellbird "
            "needs for headless calls. Update it ('agy update') and Sellbird resumes "
            "on its own."
        )
    with _capable_lock:
        _capable[key] = True
    return exe


def parse_result_payload(raw: str) -> tuple[str, dict | None]:
    """Split ``agy --print --output-format json`` output into (text, payload).

    Falls back to treating stdout as plain text when output is not a JSON
    envelope.
    """
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return raw, None
    if not isinstance(payload, dict):
        return raw, None
    if "response" in payload:
        return str(payload.get("response") or ""), payload
    if payload.get("type") == "result" and "result" in payload:
        return str(payload.get("result") or ""), payload
    return raw, None


def clear_cache():
    with _capable_lock:
        _capable.clear()
