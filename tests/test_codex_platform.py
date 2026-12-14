"""Platform-sensitive paths of the Codex adapter.

Two kinds of test, kept apart on purpose:

* Real behaviour on whatever OS runs the suite: long and non-ASCII prompts
  over stdio, paths with spaces and non-ASCII characters, launching a real
  executable from such a path, private file modes (POSIX).
* Platform support: Codex runs on macOS, Linux and Windows. These tests flip
  ``sellbird.codex._PLATFORM`` to check that any other platform is refused by
  every public Codex entry point before reading the login or starting any
  process, that the Windows npm shim resolves to the native codex.exe, and
  that Claude is unaffected. They run on every OS.
"""

import asyncio
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

import sellbird.codex as hc
from tests.test_codex import (  # noqa: F401  (pytest fixtures)
    FAKE, PROMPT, _client, _write_login, fake, native_home, private_tempdir,
)

POSIX = os.name == "posix"
posix_only = pytest.mark.skipif(not POSIX, reason="the Codex provider runs on macOS/Linux only")


# ── real behaviour on this OS ──


@posix_only
@pytest.mark.asyncio
async def test_long_non_ascii_prompt_reaches_codex_intact(fake, native_home):
    """Prompts go over the stdio pipe, never argv, so length and encoding
    don't matter (the Windows command-line limit never applies)."""
    prompt = ("Prospect wrote: Grüße aus Köln — 東京の件、ありがとう 🙏. " * 4000)[:200_000]
    await _client(native_home).run(prompt, timeout=60)
    turn = next(e for e in fake.entries() if "prompt_sha" in e)
    assert turn["prompt_chars"] == len(prompt)
    assert turn["prompt_has_non_ascii"] is True
    assert turn["prompt_sha"] == hashlib.sha256(prompt.encode()).hexdigest()
    server = next(e for e in fake.entries() if e.get("cmd") == "app-server")
    assert server["argv"] == ["app-server", "--listen", "stdio://"]


@posix_only
@pytest.mark.asyncio
async def test_paths_with_spaces_and_non_ascii(fake, tmp_path, monkeypatch):
    home = tmp_path / "Ünïcode home" / "with space"
    home.mkdir(parents=True)
    _write_login(home)
    runtimes = tmp_path / "temp dir ü 東京"
    runtimes.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(runtimes))
    result = await _client(home).run(PROMPT, timeout=30)
    assert result.text
    server = fake.servers()[1]
    assert server["codex_home"].startswith(str(runtimes))
    assert list(runtimes.iterdir()) == []  # cleaned up


@pytest.mark.asyncio
@pytest.mark.skipif(not POSIX, reason="POSIX wrapper script; Windows uses a .cmd shim")
async def test_real_executable_in_a_path_with_spaces(native_home, tmp_path, monkeypatch):
    """No routing fixture: Sellbird execs a real file whose path has spaces and
    non-ASCII, found through PATH like the npm `codex` shim."""
    bindir = tmp_path / "Program Files ü" / "codex bin"
    bindir.mkdir(parents=True)
    log = tmp_path / "wrapper.log"
    wrapper = bindir / "codex"
    wrapper.write_text(
        "#!/bin/sh\n"
        f'exec "{sys.executable}" "{FAKE}" ok "{log}" "$@"\n')
    wrapper.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}")
    assert hc.find_codex() == str(wrapper)
    result = await hc.CodexClient(native_home=native_home).run(PROMPT, timeout=30)
    assert result.text == '{"intent": "interested"}'


@pytest.mark.asyncio
@pytest.mark.skipif(not POSIX, reason="POSIX file modes")
async def test_private_runtime_and_login_copy_modes(fake, native_home):
    await _client(native_home).run(PROMPT, timeout=30)
    for server in fake.servers():
        assert server["home_mode"] == 0o700
        assert server["codex_home_mode"] == 0o700
        assert server["workspace_mode"] == 0o700
    assert fake.servers()[1]["auth_mode_bits"] == 0o600


def test_environment_allowlist_is_case_insensitive_and_drops_secrets():
    env = hc.build_child_env("/p", "/p/h", base_env={
        "Path": "C:\\bin", "PATHEXT": ".COM;.EXE;.CMD", "SystemRoot": "C:\\Windows",
        "ComSpec": "cmd.exe", "OPENAI_API_KEY": "sk-x", "openai_base_url": "https://x",
        "CODEX_HOME": "C:\\real", "GITHUB_TOKEN": "t", "AWS_PROFILE": "p",
        "HTTPS_PROXY": "http://proxy:8080", "LC_CTYPE": "UTF-8",
    })
    assert {"Path", "PATHEXT", "SystemRoot", "ComSpec", "HTTPS_PROXY", "LC_CTYPE"} <= set(env)
    for dropped in ("OPENAI_API_KEY", "openai_base_url", "GITHUB_TOKEN", "AWS_PROFILE"):
        assert dropped not in env
    assert env["CODEX_HOME"] == "/p/h" and env["HOME"] == "/p"


# ── Windows: supported; other platforms are refused up front (runs on every OS) ──


@pytest.fixture
def on_unsupported(monkeypatch):
    monkeypatch.setattr(hc, "_PLATFORM", "freebsd14")

    def no_login_read(*a, **k):
        raise AssertionError("the native login must not be read on an unsupported platform")

    monkeypatch.setattr(hc.Path, "read_text", no_login_read)


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", ["run", "read_rate_limits", "preflight"])
async def test_unsupported_platform_is_refused_before_login_or_runtime(fake, native_home,
                                                                       on_unsupported, surface):
    client = _client(native_home)
    call = {"run": lambda: client.run(PROMPT, timeout=30),
            "read_rate_limits": lambda: client.read_rate_limits(timeout=30),
            "preflight": lambda: client.preflight(timeout=30)}[surface]
    with pytest.raises(hc.CodexError) as err:
        await call()
    assert err.value.kind == "setup" and not err.value.retryable
    assert "macOS, Linux and Windows" in str(err.value)
    assert "brain.provider: claude" in str(err.value)
    assert fake.entries() == []  # no CLI process of any kind


def test_unsupported_setup_checks_refuse_codex(native_home, on_unsupported):
    for check in (lambda: hc.check_native_auth(native_home), lambda: hc.check_cli_version("codex")):
        with pytest.raises(hc.CodexError) as err:
            check()
        assert "macOS, Linux and Windows" in str(err.value)


@pytest.mark.asyncio
async def test_unsupported_quota_and_brain_pause_cleanly(on_unsupported, tmp_path):
    import json as _json

    from sellbird.brain import BRAIN_STATUS_KEY, Brain
    from sellbird.config import BrainConfig
    from sellbird.state import StateManager

    state = StateManager(str(tmp_path / "w.db"))
    await state.init_db()
    brain = Brain(state, BrainConfig(provider="codex", model="gpt-5.5"))
    assert await brain.quota.get_utilization() is None
    problem = await brain.preflight()
    assert "macOS, Linux and Windows" in problem
    stored = _json.loads(await state.get_setting(BRAIN_STATUS_KEY))
    assert stored["status"] == "paused" and stored["kind"] == "setup"
    assert await brain.think("hi") == ""


def test_unsupported_setup_offers_claude_instead(monkeypatch, on_unsupported, capsys):
    import sellbird.setup as setup_mod
    from sellbird.config import BrainConfig

    answers = iter(["codex", "claude", ""])
    monkeypatch.setattr(setup_mod, "_ask", lambda *a, **k: next(answers))
    assert setup_mod._ask_brain_config() == BrainConfig()
    assert "macOS, Linux and Windows" in capsys.readouterr().out


def test_windows_is_a_supported_platform(monkeypatch):
    monkeypatch.setattr(hc, "_PLATFORM", "win32")
    hc.require_supported_platform()  # no error


def _npm_layout(root, nested: bool, machine_dir="codex-win32-x64",
                triple="x86_64-pc-windows-msvc", size=8192):
    """A fake npm install: the codex.cmd shim and the native exe it wraps."""
    root.mkdir(parents=True, exist_ok=True)
    shim = root / "codex.cmd"
    shim.write_text("@ECHO off\r\n", encoding="utf-8")
    base = root / "node_modules" / "@openai"
    pkg = (base / "codex" / "node_modules" / "@openai" / machine_dir) if nested else base / machine_dir
    exe = pkg / "vendor" / triple / "bin" / "codex.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ" + b"\0" * (size - 2))
    return shim, exe


@pytest.mark.parametrize("nested", [False, True])
def test_windows_shim_resolves_to_native_exe(monkeypatch, tmp_path, nested):
    import platform
    shim, exe = _npm_layout(tmp_path / "npm", nested)
    monkeypatch.setattr(hc, "_PLATFORM", "win32")
    monkeypatch.setattr(platform, "machine", lambda: "AMD64")
    monkeypatch.setattr(hc.shutil, "which", lambda name, **k: str(shim))
    assert hc.find_codex() == str(exe)


def test_windows_local_install_bin_shim_resolves(monkeypatch, tmp_path):
    import platform
    modules = tmp_path / "proj" / "node_modules"
    exe = modules / "@openai" / "codex-win32-arm64" / "vendor" / "aarch64-pc-windows-msvc" / "bin" / "codex.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ" + b"\0" * 8190)
    shim = modules / ".bin" / "codex.cmd"
    shim.parent.mkdir(parents=True)
    shim.write_text("@ECHO off\r\n", encoding="utf-8")
    monkeypatch.setattr(hc, "_PLATFORM", "win32")
    monkeypatch.setattr(platform, "machine", lambda: "ARM64")
    monkeypatch.setattr(hc.shutil, "which", lambda name, **k: str(shim))
    assert hc.find_codex() == str(exe)


@pytest.mark.parametrize("size", [None, 10])  # missing, or an install-script placeholder
def test_windows_shim_without_native_exe_is_refused(monkeypatch, tmp_path, size):
    import platform
    if size is None:
        shim = tmp_path / "npm" / "codex.cmd"
        shim.parent.mkdir(parents=True)
        shim.write_text("@ECHO off\r\n", encoding="utf-8")
    else:
        shim, _ = _npm_layout(tmp_path / "npm", False, size=size)
    monkeypatch.setattr(hc, "_PLATFORM", "win32")
    monkeypatch.setattr(platform, "machine", lambda: "AMD64")
    monkeypatch.setattr(hc.shutil, "which", lambda name, **k: str(shim))
    with pytest.raises(hc.CodexError) as err:
        hc.find_codex()
    assert err.value.kind == "setup" and "codex.exe" in str(err.value)


def test_non_windows_path_is_used_as_found(monkeypatch):
    monkeypatch.setattr(hc, "_PLATFORM", "linux")
    monkeypatch.setattr(hc.shutil, "which", lambda name, **k: "/usr/local/bin/codex")
    assert hc.find_codex() == "/usr/local/bin/codex"


def test_child_env_points_windows_profile_at_private_root():
    env = hc.build_child_env("C:\\p", "C:\\p\\h", base_env={
        "USERPROFILE": "C:\\Users\\real", "Path": "C:\\bin"})
    assert env["USERPROFILE"] == "C:\\p" and env["HOME"] == "C:\\p"
    assert env["CODEX_HOME"] == "C:\\p\\h"


@pytest.mark.asyncio
async def test_windows_kill_ends_the_whole_tree(monkeypatch):
    calls = []
    monkeypatch.setattr(hc, "_PLATFORM", "win32")
    monkeypatch.setattr(hc.subprocess, "run", lambda cmd, **k: calls.append(cmd))

    class Proc:
        pid = 4321
        returncode = None
        killed = False

        def kill(self):
            self.killed = True

        async def wait(self):
            return 0

    proc = Proc()
    await hc._kill_tree(proc)
    assert calls == [["taskkill", "/F", "/T", "/PID", "4321"]]


@pytest.mark.asyncio
async def test_claude_is_unaffected_on_windows(monkeypatch, tmp_path):
    import sellbird.brain as brain_mod
    from sellbird.brain import Brain
    from sellbird.state import StateManager

    monkeypatch.setattr(hc, "_PLATFORM", "win32")

    class Proc:
        returncode = 0

        async def communicate(self, data=None):
            return b'{"type": "result", "result": "ok", "session_id": "s"}', b""

    async def fake_claude(*cmd, **kwargs):
        assert cmd[0] == "claude"
        return Proc()

    monkeypatch.setattr(brain_mod.asyncio, "create_subprocess_exec", fake_claude)
    state = StateManager(str(tmp_path / "c.db"))
    await state.init_db()
    brain = Brain(state)
    assert await brain.preflight() == ""
    assert await brain.think("hello") == "ok"
