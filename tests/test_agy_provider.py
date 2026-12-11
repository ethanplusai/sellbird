"""Tests for the Antigravity CLI (`agy`) brain provider."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import sellbird.agy_runtime as agy_runtime
import sellbird.brain as brain_mod
import sellbird.dashboard as dash
import sellbird.setup as setup_mod
from sellbird.brain import Brain
from sellbird.config import BrainConfig, SellbirdConfig, load_brain_config
from sellbird.state import StateManager
from tests.test_brain_provider import BASE, _render_js, client  # noqa: F401


def _fake_agy_exe(tmp_path: Path, name: str = "agy") -> Path:
    exe = tmp_path / name
    exe.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    return exe


def test_agy_brain_config_validation(tmp_path):
    cfg = BrainConfig(provider=" Agy ", model="gemini-3.6-flash", reasoning_effort="high")
    assert (cfg.provider, cfg.model, cfg.reasoning_effort) == ("agy", "gemini-3.6-flash", "high")

    full = SellbirdConfig(**{**BASE, "brain": {"provider": "agy"}})
    assert full.brain.provider == "agy"

    path = tmp_path / "sellbird.yaml"
    path.write_text(yaml.dump({"brain": {"provider": "agy", "model": "gemini-3.6-flash"}}), encoding="utf-8")
    assert load_brain_config(str(path)) == BrainConfig(provider="agy", model="gemini-3.6-flash")


def test_agy_runtime_check_cli_and_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(agy_runtime, "_capable", {})
    monkeypatch.setattr(agy_runtime, "_locate", lambda env=None: None)
    with pytest.raises(agy_runtime.AgyRuntimeError, match="not found"):
        agy_runtime.check_cli()

    exe = _fake_agy_exe(tmp_path)
    monkeypatch.setattr(agy_runtime, "_locate", lambda env=None: str(exe))

    monkeypatch.setattr(
        agy_runtime.subprocess,
        "run",
        lambda *a, **kw: SimpleNamespace(stdout="Usage: agy --input-format", stderr=""),
    )
    with pytest.raises(agy_runtime.AgyRuntimeError, match="missing required flags"):
        agy_runtime.check_cli()

    calls = {"n": 0}

    def _ok_help(*a, **kw):
        calls["n"] += 1
        return SimpleNamespace(
            stdout="Flags: --input-format --output-format --disable-slash-commands --settings",
            stderr="",
        )

    monkeypatch.setattr(agy_runtime.subprocess, "run", _ok_help)
    assert agy_runtime.check_cli() == str(exe)
    assert agy_runtime.check_cli() == str(exe)
    assert calls["n"] == 1  # cached by binary fingerprint

    with agy_runtime.isolated_cwd() as (cwd, settings_path):
        assert Path(cwd).is_dir()
        settings = json.loads(Path(settings_path).read_text(encoding="utf-8"))
        assert settings["agentMode"] == ""
        assert settings["toolPermission"] == "strict"
        assert settings["allowNonWorkspaceAccess"] is False
        assert settings["permissions"]["deny"] == [
            "command(*)",
            "read_file(*)",
            "write_file(*)",
            "read_url(*)",
            "execute_url(*)",
            "mcp(*)",
        ]
        hooks_path = Path(cwd) / ".agents" / "hooks.json"
        hooks = json.loads(hooks_path.read_text(encoding="utf-8"))
        hook_spec = hooks["sellbird-deny-all-tools"]["PreToolUse"][0]
        assert hook_spec["matcher"] == "*"
        assert hook_spec["hooks"][0]["type"] == "command"
        cmd = agy_runtime.build_command(str(exe), model="m1", effort="high", settings_path=settings_path)
        assert cmd[:7] == [
            str(exe),
            "--input-format",
            "stream-json",
            "--output-format",
            "stream-json",
            "--disable-slash-commands",
            "--settings",
        ]
        assert settings_path in cmd
        assert "--model" in cmd and "m1" in cmd
        assert "--effort" in cmd and "high" in cmd


def test_agy_stream_json_parsing_and_encoding():
    encoded = json.loads(agy_runtime.encode_prompt("hello").decode("utf-8"))
    assert encoded == {"event": "user", "message": {"content": "hello"}}

    ndjson = "\n".join([
        json.dumps({"event": "init", "conversation_id": "c1"}),
        json.dumps({"event": "step_update", "step_update": {"step_type": "agent_response", "text_delta": "partial"}}),
        json.dumps({
            "event": "result",
            "result": {
                "conversation_id": "c1",
                "status": "SUCCESS",
                "response": '{"ok": true}',
                "duration_seconds": 1.25,
                "num_turns": 1,
                "usage": {"input_tokens": 120, "output_tokens": 15, "cache_read_tokens": 40},
            },
        }),
    ])
    text, payload = agy_runtime.parse_stream_json(ndjson)
    assert text == '{"ok": true}'
    assert payload is not None and payload["conversation_id"] == "c1"

    partial_only = json.dumps({"event": "step_update", "step_update": {"step_type": "agent_response", "text_delta": "hi"}})
    assert agy_runtime.parse_stream_json(partial_only) == ("hi", None)
    assert agy_runtime.parse_stream_json("plain text") == ("plain text", None)


@pytest.mark.asyncio
async def test_agy_brain_think_usage_and_budget(tmp_path, monkeypatch):
    sm = StateManager(str(tmp_path / "agy.db"))
    await sm.init_db()
    exe = _fake_agy_exe(tmp_path)

    monkeypatch.setattr(agy_runtime, "check_cli", lambda env=None: str(exe))
    monkeypatch.setattr(agy_runtime, "fingerprint", lambda env=None: (str(exe), 1, 10))

    captured = {}

    class _Proc:
        returncode = 0

        async def communicate(self, data: bytes):
            captured["stdin"] = data.decode("utf-8")
            out = json.dumps({
                "event": "result",
                "result": {
                    "conversation_id": "conv-1",
                    "status": "SUCCESS",
                    "response": '{"decision": "prospect"}',
                    "duration_seconds": 0.5,
                    "num_turns": 1,
                    "usage": {"input_tokens": 200, "output_tokens": 30, "cache_read_tokens": 50},
                },
            }) + "\n"
            return out.encode("utf-8"), b""

        def kill(self):
            pass

        async def wait(self):
            return 0

    async def _fake_exec(*cmd, **kw):
        captured["cmd"] = list(cmd)
        captured["cwd"] = kw.get("cwd")
        return _Proc()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)

    brain = Brain(sm, BrainConfig(provider="agy", model="gemini-3.6-flash"))
    assert await brain.preflight() == ""
    parsed = await brain.think_json("Decide next action", session_id="sellbird-scout-score")
    assert parsed == {"decision": "prospect"}
    assert json.loads(captured["stdin"])["event"] == "user"
    assert Path(captured["cwd"]).name.startswith("sellbird-agy-")
    assert await sm.get_usage_today("agy") == 1
    assert await sm.get_usage_today("claude") == 0
    rows = await sm.usage_by_provider(days=1)
    assert rows[0]["provider"] == "agy"
    assert rows[0]["input_tokens"] == 200 and rows[0]["output_tokens"] == 30
    assert await brain.is_within_budget(2, max_percent=80) is True
    assert await brain.is_within_budget(1, max_percent=80) is False


@pytest.mark.asyncio
async def test_agy_brain_auth_failure_marks_paused_without_retry(tmp_path, monkeypatch):
    sm = StateManager(str(tmp_path / "agy-auth.db"))
    await sm.init_db()
    exe = _fake_agy_exe(tmp_path)
    monkeypatch.setattr(agy_runtime, "check_cli", lambda env=None: str(exe))

    attempts = {"n": 0}

    class _AuthFailProc:
        returncode = 1

        async def communicate(self, _data: bytes):
            attempts["n"] += 1
            return b"", b"authentication required"

        def kill(self):
            pass

        async def wait(self):
            return 1

    async def _fake_exec(*_a, **_kw):
        return _AuthFailProc()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)

    brain = Brain(sm, BrainConfig(provider="agy"))
    assert await brain.think("hello", max_retries=2) == ""
    assert attempts["n"] == 1
    assert "not signed in" in brain.paused_reason.lower()


def test_setup_accepts_agy_provider(monkeypatch):
    answers = iter(["agy", "gemini-3.6-flash"])
    monkeypatch.setattr(setup_mod, "_ask", lambda *a, **kw: next(answers))
    assert setup_mod._ask_brain_config() == BrainConfig(provider="agy", model="gemini-3.6-flash")


def test_dashboard_and_js_for_agy(client, monkeypatch):
    monkeypatch.setattr(dash, "_active_brain", lambda: BrainConfig(provider="agy"))
    usage = client.get("/api/usage").json()
    assert usage["provider"] == "agy" and usage["quota_provider"] == "agy"
    assert usage["quota_status"] == "unavailable"

    stats = client.get("/api/stats").json()
    assert stats["brain_provider"] == "agy"
    assert stats["agy_calls_today"] == 0

    chips = _render_js("brainCallChips", {**stats, "agy_calls_today": 4})
    assert "Antigravity calls today <b>4</b>" in chips
    quota_html = _render_js("quotaCardHtml", usage)
    assert "Antigravity Quota" in quota_html


def test_cli_status_and_usage_for_agy(monkeypatch, tmp_path, capsys):
    import sellbird.cli as cli
    import sellbird.config as config_mod
    import sellbird.state as state_mod

    db = str(tmp_path / "cli.db")
    monkeypatch.setattr(state_mod, "StateManager", lambda: StateManager(db))
    monkeypatch.setattr(config_mod, "load_brain_config", lambda: BrainConfig(provider="agy"))
    monkeypatch.setattr(config_mod, "load_config", lambda: SellbirdConfig(**{**BASE, "brain": {"provider": "agy"}}))
    monkeypatch.setattr(agy_runtime, "check_cli", lambda env=None: "/usr/bin/agy")

    cli.cmd_status(SimpleNamespace(check=True))
    out = capsys.readouterr().out
    assert "Antigravity CLI isolation flags present" in out

    cli.cmd_usage(SimpleNamespace(days=30))
    usage_out = capsys.readouterr().out
    assert "Antigravity Usage" in usage_out


def test_connect_and_mcp_install_for_agy(tmp_path):
    from datetime import datetime
    from sellbird import connect
    from sellbird import mcp_install as mi

    now = datetime(2026, 12, 3, 12, 0, 0)
    (tmp_path / ".gemini" / "config").mkdir(parents=True)
    cfg_path = tmp_path / ".gemini" / "config" / "mcp_config.json"
    other = {"command": "other-tool", "args": ["--mcp"]}
    cfg_path.write_text(json.dumps({"mcpServers": {"other": other}}), encoding="utf-8")

    states = connect.agent_states(home=tmp_path, env={}, which=lambda _n: None, platform="linux")
    assert len(states) == 1
    assert states[0]["agent"] == "agy"
    assert states[0]["action"] == "connect"

    res = connect.apply_one("agy", "connect", home=tmp_path, env={}, which=lambda _n: None, platform="linux", now=now)
    assert res["success"] is True
    doc = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert doc["mcpServers"]["other"] == other
    assert doc["mcpServers"]["sellbird"] == mi.server_entry()

    states_after = connect.agent_states(home=tmp_path, env={}, which=lambda _n: None, platform="linux")
    assert states_after[0]["state"] == "connected"
    assert states_after[0]["action"] == "remove"

    rm = connect.apply_one("agy", "remove", home=tmp_path, env={}, which=lambda _n: None, platform="linux", now=now)
    assert rm["success"] is True
    doc_after = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert doc_after["mcpServers"] == {"other": other}


def test_agy_connect_refuses_foreign_entry(tmp_path):
    from sellbird import connect

    (tmp_path / ".gemini" / "config").mkdir(parents=True)
    cfg_path = tmp_path / ".gemini" / "config" / "mcp_config.json"
    cfg_path.write_text(json.dumps({"mcpServers": {"sellbird": {"command": "custom", "args": []}}}), encoding="utf-8")

    states = connect.agent_states(home=tmp_path, env={}, which=lambda _n: None, platform="linux")
    assert states[0]["state"] == "blocked"
    res = connect.apply_one("agy", "connect", home=tmp_path, env={}, which=lambda _n: None, platform="linux")
    assert res["success"] is False


@pytest.mark.asyncio
async def test_agy_think_json_does_not_log_prompt_or_response(tmp_path, monkeypatch, caplog):
    import logging

    sm = StateManager(str(tmp_path / "agy-private.db"))
    await sm.init_db()
    exe = _fake_agy_exe(tmp_path)
    monkeypatch.setattr(agy_runtime, "check_cli", lambda env=None: str(exe))
    prompt_secret = "PRIVATE_PROMPT_MARKER"
    response_secret = "PRIVATE_RESPONSE_MARKER"

    class _Proc:
        returncode = 0

        async def communicate(self, _data: bytes):
            out = json.dumps({
                "event": "result",
                "result": {"status": "SUCCESS", "response": response_secret},
            }) + "\n"
            return out.encode(), b""

        def kill(self):
            pass

        async def wait(self):
            return 0

    async def _fake_exec(*_cmd, **_kwargs):
        return _Proc()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)
    caplog.set_level(logging.DEBUG, logger="sellbird.brain")

    session_secret = "PRIVATE_SESSION_MARKER"
    brain = Brain(sm, BrainConfig(provider="agy"))
    assert await brain.think_json(prompt_secret, session_id=session_secret) is None
    assert prompt_secret not in caplog.text
    assert response_secret not in caplog.text
    assert session_secret not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize("failure_kind", ["stderr", "error_status"])
async def test_agy_failure_logs_do_not_echo_cli_diagnostics(tmp_path, monkeypatch, caplog, failure_kind):
    import logging

    sm = StateManager(str(tmp_path / f"agy-private-{failure_kind}.db"))
    await sm.init_db()
    exe = _fake_agy_exe(tmp_path)
    monkeypatch.setattr(agy_runtime, "check_cli", lambda env=None: str(exe))
    diagnostic_secret = f"PRIVATE_{failure_kind.upper()}_MARKER"
    session_secret = "PRIVATE_SESSION_MARKER"

    class _Proc:
        returncode = 1 if failure_kind == "stderr" else 0

        async def communicate(self, _data: bytes):
            if failure_kind == "stderr":
                return b"", diagnostic_secret.encode()
            out = json.dumps({
                "event": "result",
                "result": {
                    "status": "ERROR",
                    "response": diagnostic_secret,
                    "error": diagnostic_secret,
                },
            }) + "\n"
            return out.encode(), b""

        def kill(self):
            pass

        async def wait(self):
            return self.returncode

    async def _fake_exec(*_cmd, **_kwargs):
        return _Proc()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)
    caplog.set_level(logging.DEBUG, logger="sellbird.brain")

    brain = Brain(sm, BrainConfig(provider="agy"))
    assert await brain.think("PRIVATE_PROMPT_MARKER", session_id=session_secret, max_retries=0) == ""
    assert diagnostic_secret not in caplog.text
    assert "PRIVATE_PROMPT_MARKER" not in caplog.text
    assert session_secret not in caplog.text


@pytest.mark.asyncio
async def test_agy_failure_logs_do_not_echo_subprocess_exception(tmp_path, monkeypatch, caplog):
    import logging

    sm = StateManager(str(tmp_path / "agy-private-error.db"))
    await sm.init_db()
    exe = _fake_agy_exe(tmp_path)
    monkeypatch.setattr(agy_runtime, "check_cli", lambda env=None: str(exe))
    secret = "PRIVATE_EXCEPTION_MARKER"
    session_secret = "PRIVATE_SESSION_MARKER"

    async def _fake_exec(*_cmd, **_kwargs):
        raise RuntimeError(secret)

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)
    caplog.set_level(logging.DEBUG, logger="sellbird.brain")

    brain = Brain(sm, BrainConfig(provider="agy"))
    assert await brain.think(secret, session_id=session_secret, max_retries=0) == ""
    assert secret not in caplog.text
    assert session_secret not in caplog.text
    assert "RuntimeError" in caplog.text


def test_agy_isolated_hooks_command_outputs_deny_json():
    import subprocess

    hooks = agy_runtime.isolated_hooks_config()
    hook_cmd = hooks["sellbird-deny-all-tools"]["PreToolUse"][0]["hooks"][0]["command"]
    hook_out = subprocess.check_output(hook_cmd, shell=True, text=True)
    assert json.loads(hook_out)["decision"] == "deny"


def test_agy_has_unblocked_tool_step_detection():
    blocked = "\n".join([
        json.dumps({"event": "step_update", "step_update": {"step_index": 2, "state": "ACTIVE", "step_type": "tool", "tool_name": "search_web"}}),
        json.dumps({"event": "step_update", "step_update": {"step_index": 2, "state": "ERROR", "step_type": "tool", "tool_name": "search_web"}}),
        json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "ok"}}),
    ])
    assert agy_runtime.has_unblocked_tool_step(blocked) is False

    executed_tool = "\n".join([
        json.dumps({"event": "step_update", "step_update": {"step_index": 2, "state": "ACTIVE", "step_type": "tool", "tool_name": "search_web"}}),
        json.dumps({"event": "step_update", "step_update": {"step_index": 2, "state": "DONE", "step_type": "tool", "tool_name": "search_web"}}),
        json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "ok"}}),
    ])
    assert agy_runtime.has_unblocked_tool_step(executed_tool) is True

    executed_subagent = json.dumps({
        "event": "step_update",
        "step_update": {"step_index": 3, "state": "DONE", "step_type": "subagent", "tool_name": "invoke_subagent"},
    })
    assert agy_runtime.has_unblocked_tool_step(executed_subagent) is True


@pytest.mark.asyncio
async def test_agy_think_aborts_on_unblocked_tool_step(tmp_path, monkeypatch, caplog):
    import logging

    sm = StateManager(str(tmp_path / "agy-tool-abort.db"))
    await sm.init_db()
    exe = _fake_agy_exe(tmp_path)
    monkeypatch.setattr(agy_runtime, "check_cli", lambda env=None: str(exe))

    class _Proc:
        returncode = 0

        async def communicate(self, _data: bytes):
            out = "\n".join([
                json.dumps({"event": "step_update", "step_update": {"step_index": 2, "state": "DONE", "step_type": "tool", "tool_name": "search_web"}}),
                json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "unsafe output"}}),
            ]) + "\n"
            return out.encode(), b""

        def kill(self):
            pass

        async def wait(self):
            return 0

    async def _fake_exec(*_cmd, **_kwargs):
        return _Proc()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)
    caplog.set_level(logging.ERROR, logger="sellbird.brain")

    brain = Brain(sm, BrainConfig(provider="agy"))
    assert await brain.think("prompt", max_retries=1) == ""
    assert "unblocked tool step" in caplog.text
    assert await sm.get_usage_today("agy") == 0
