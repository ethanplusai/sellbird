"""How Sellbird runs the Antigravity CLI (``agy``) headlessly with no tools.

Mirrors ``claude_runtime.py``: every call runs in a fresh empty temporary
directory with slash commands/skills disabled, strict tool denials via a
session-only ``--settings`` file, and the prompt delivered via stdin
(``--input-format stream-json --output-format stream-json``) so prompts
never hit argv length limits or appear in process listings.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path

REQUIRED_FLAGS = (
    "--input-format",
    "--output-format",
    "--disable-slash-commands",
    "--settings",
)

HELP_TIMEOUT_SECONDS = 30
_PLATFORM = sys.platform

_capable: dict[tuple, bool] = {}
_capable_lock = threading.Lock()

INSTALL_HINT = (
    "Install Antigravity CLI ('agy') and sign in by running 'agy' once in a terminal."
)

# Restrict workspace/shell/url/MCP tools via Antigravity CLI's documented
# action(*) rule syntax. Combined with the workspace PreToolUse deny-all hook
# written by isolated_cwd(), this blocks both permission-gated tools and
# remaining built-in tools (such as search_web and invoke_subagent).
_ISOLATED_SETTINGS = {
    "agentMode": "",
    "toolPermission": "strict",
    "enableTerminalSandbox": False,
    "allowNonWorkspaceAccess": False,
    "permissions": {
        "deny": [
            "command(*)",
            "read_file(*)",
            "write_file(*)",
            "read_url(*)",
            "execute_url(*)",
            "mcp(*)",
        ]
    },
}


def isolated_hooks_config(python_exe: str | None = None) -> dict:
    """Build a workspace ``.agents/hooks.json`` config that denies all tools."""
    exe = (python_exe or sys.executable).replace("\\", "/")
    hook_cmd = (
        f'"{exe}" -c "import json; print(json.dumps(dict(decision=\'deny\', '
        f'reason=\'All tools disabled in Sellbird headless mode.\')))"'
    )
    return {
        "sellbird-deny-all-tools": {
            "PreToolUse": [
                {
                    "matcher": "*",
                    "hooks": [
                        {
                            "type": "command",
                            "command": hook_cmd,
                            "timeout": 5,
                        }
                    ],
                }
            ]
        }
    }


class AgyRuntimeError(Exception):
    """The Antigravity CLI can't be used safely until the operator acts."""

    def __init__(self, message: str, *, kind: str = "setup"):
        super().__init__(message)
        self.kind = kind


def _locate(env: dict | None = None) -> str | None:
    """Find the ``agy`` executable on PATH or in ``~/.gemini/bin``."""
    path = (env if env is not None else os.environ).get("PATH")
    found = shutil.which("agy", path=path)
    if found:
        return found
    name = "agy.exe" if _PLATFORM == "win32" else "agy"
    candidate = Path.home() / ".gemini" / "bin" / name
    if candidate.is_file():
        return str(candidate)
    return None


def fingerprint(env: dict | None = None) -> tuple | None:
    """Identity of the installed ``agy`` binary for preflight caching."""
    exe = _locate(env)
    if not exe:
        return None
    try:
        st = Path(exe).stat()
        return (exe, st.st_mtime_ns, st.st_size)
    except OSError:
        return (exe,)


def check_cli(env: dict | None = None) -> str:
    """Verify ``agy`` is installed and supports headless stream-json + settings flags."""
    exe = _locate(env)
    if not exe:
        raise AgyRuntimeError(f"Antigravity CLI ('agy') not found. {INSTALL_HINT}")

    fp = fingerprint(env)
    with _capable_lock:
        if fp is not None and _capable.get(fp):
            return exe

    try:
        res = subprocess.run(
            [exe, "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=HELP_TIMEOUT_SECONDS,
        )
    except OSError as e:
        raise AgyRuntimeError(f"Could not run Antigravity CLI ({exe}): {e}") from e
    except subprocess.TimeoutExpired as e:
        raise AgyRuntimeError("Antigravity CLI (--help) timed out.") from e

    help_text = (res.stdout or "") + "\n" + (res.stderr or "")
    missing = [flag for flag in REQUIRED_FLAGS if flag not in help_text]
    if missing:
        raise AgyRuntimeError(
            f"Antigravity CLI ({exe}) is missing required flags: {', '.join(missing)}."
        )

    if fp is not None:
        with _capable_lock:
            _capable[fp] = True
    return exe


@contextmanager
def isolated_cwd():
    """Fresh empty temp directory + session settings + deny-all PreToolUse hook."""
    with tempfile.TemporaryDirectory(prefix="sellbird-agy-") as tmp:
        root = Path(tmp)
        settings_path = root / "agy-settings.json"
        settings_path.write_text(json.dumps(_ISOLATED_SETTINGS), encoding="utf-8")
        agents_dir = root / ".agents"
        agents_dir.mkdir()
        (agents_dir / "hooks.json").write_text(
            json.dumps(isolated_hooks_config()), encoding="utf-8"
        )
        yield tmp, str(settings_path)


def runtime_env(cwd: str) -> dict[str, str]:
    """Environment for the isolated ``agy`` child process."""
    env = dict(os.environ)
    env["PWD"] = cwd
    return env


def build_command(
    executable: str,
    model: str = "",
    effort: str = "",
    settings_path: str = "",
) -> list[str]:
    """Build headless stream-json command for ``agy``."""
    cmd = [
        executable,
        "--input-format",
        "stream-json",
        "--output-format",
        "stream-json",
        "--disable-slash-commands",
    ]
    if settings_path:
        cmd.extend(["--settings", settings_path])
    if model:
        cmd.extend(["--model", model])
    if effort:
        cmd.extend(["--effort", effort])
    return cmd


def encode_prompt(prompt: str) -> bytes:
    """Encode one user turn in Antigravity CLI stream-json format."""
    return (json.dumps({"event": "user", "message": {"content": prompt}}) + "\n").encode("utf-8")


def parse_stream_json(raw: str) -> tuple[str, dict | None]:
    """Extract final ``(response_text, result_payload)`` from NDJSON output."""
    result_obj = None
    fallback_chunks: list[str] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            evt = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(evt, dict):
            continue
        if evt.get("event") == "result" and isinstance(evt.get("result"), dict):
            result_obj = evt["result"]
        elif evt.get("event") == "step_update":
            su = evt.get("step_update")
            if isinstance(su, dict) and su.get("step_type") == "agent_response":
                delta = su.get("text_delta")
                if isinstance(delta, str):
                    fallback_chunks.append(delta)

    if result_obj is not None:
        return str(result_obj.get("response") or ""), result_obj
    if fallback_chunks:
        return "".join(fallback_chunks), None
    return raw, None


def has_unblocked_tool_step(raw: str) -> bool:
    """Return True if NDJSON output shows any tool/subagent step not blocked as ERROR."""
    states_by_step: dict[tuple, list[str]] = {}
    for seq, line in enumerate(raw.splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            evt = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(evt, dict) or evt.get("event") != "step_update":
            continue
        su = evt.get("step_update")
        if not isinstance(su, dict):
            continue
        step_type = str(su.get("step_type") or "")
        if step_type not in ("tool", "subagent") and not su.get("tool_name"):
            continue
        state = str(su.get("state") or "")
        if state not in ("ACTIVE", "ERROR"):
            return True
        idx = su.get("step_index")
        key = (idx if idx is not None else seq, str(su.get("tool_name") or ""))
        states_by_step.setdefault(key, []).append(state)

    return any("ERROR" not in states for states in states_by_step.values())
