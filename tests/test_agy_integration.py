"""Tests for Antigravity CLI (`agy`) brain and MCP connect integration."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from sellbird import agy_runtime, connect, mcp_install as mi
from sellbird.config import BRAIN_PROVIDERS, BrainConfig


def test_agy_in_brain_providers():
    assert "agy" in BRAIN_PROVIDERS
    cfg = BrainConfig(provider="agy", model="gemini-4-neon", reasoning_effort="high")
    assert cfg.provider == "agy"
    assert cfg.model == "gemini-4-neon"
    assert cfg.reasoning_effort == "high"


def test_agy_runtime_missing_flags():
    full_help = "Usage: agy\n  --print\n  --output-format\n  --disable-slash-commands\n  --sandbox\n"
    assert agy_runtime.missing_flags(full_help) == []
    partial_help = "Usage: agy\n  --print\n"
    assert "--output-format" in agy_runtime.missing_flags(partial_help)
    assert "--disable-slash-commands" in agy_runtime.missing_flags(partial_help)


def test_agy_runtime_build_command():
    cmd = agy_runtime.build_command(
        "/usr/bin/agy",
        model="gemini-4-neon",
        effort="medium",
        timeout_seconds=120,
    )
    assert cmd[0] == "/usr/bin/agy"
    assert "--print" in cmd
    assert "--output-format" in cmd and "json" in cmd
    assert "--disable-slash-commands" in cmd
    assert "--sandbox" in cmd
    assert "--print-timeout" in cmd and "120s" in cmd
    assert "--model" in cmd and "gemini-4-neon" in cmd
    assert "--effort" in cmd and "medium" in cmd


def test_agy_runtime_parse_result_payload():
    envelope = json.dumps({
        "conversation_id": "abc-123",
        "status": "SUCCESS",
        "response": "Hello from agy!",
        "duration_seconds": 1.5,
        "num_turns": 1,
        "usage": {"input_tokens": 100, "output_tokens": 12},
    })
    text, payload = agy_runtime.parse_result_payload(envelope)
    assert text == "Hello from agy!"
    assert payload is not None
    assert payload["conversation_id"] == "abc-123"

    # Plain-text fallback
    text2, payload2 = agy_runtime.parse_result_payload("plain text reply")
    assert text2 == "plain text reply"
    assert payload2 is None


def test_mcp_install_agy_direct_add_and_remove(tmp_path: Path):
    cfg = tmp_path / ".gemini" / "config" / "mcp_config.json"
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({
        "mcpServers": {
            "other": {"command": "npx", "args": ["-y", "other-server"]},
        }
    }), encoding="utf-8")

    change = mi.plan_agy(home=tmp_path, which=lambda _: None)
    assert change.client == "agy"
    assert change.action == "add"
    assert change.path == cfg

    msg = mi.apply_change(change, now=datetime(2026, 12, 20, 12, 0, 0))
    assert "Added Sellbird to Antigravity CLI" in msg

    saved = json.loads(cfg.read_text(encoding="utf-8"))
    assert "other" in saved["mcpServers"]
    assert saved["mcpServers"]["sellbird"] == mi.server_entry()

    # Re-plan sees it as already connected
    again = mi.plan_agy(home=tmp_path, which=lambda _: None)
    assert again.action == "none"

    # Uninstall removes only our entry
    rm = mi.plan_uninstall_agy(home=tmp_path, which=lambda _: None)
    assert rm.action == "remove"
    mi.apply_change(rm, now=datetime(2026, 12, 20, 12, 0, 1))
    after = json.loads(cfg.read_text(encoding="utf-8"))
    assert "other" in after["mcpServers"]
    assert "sellbird" not in after["mcpServers"]


def test_mcp_install_agy_refuses_foreign_entry(tmp_path: Path):
    cfg = tmp_path / ".gemini" / "config" / "mcp_config.json"
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({
        "mcpServers": {
            "sellbird": {"command": "/usr/bin/something-else", "args": []},
        }
    }), encoding="utf-8")

    change = mi.plan_agy(home=tmp_path, which=lambda _: None)
    assert change.action == "refuse"
    assert mi.REFUSE_FOREIGN_AGY == change.reason


def test_mcp_install_agy_cli_argv():
    argv = mi._agy_cli_argv("agy.exe", "add", {
        "command": "python.exe",
        "args": ["-P", "-m", "sellbird", "mcp"],
        "env": {"SELLBIRD_HOME": "C:\\sellbird"},
    })
    assert argv == (
        "agy.exe", "mcp", "add",
        "--env", "SELLBIRD_HOME=C:\\sellbird",
        "sellbird", "--",
        "python.exe", "-P", "-m", "sellbird", "mcp",
    )


def test_connect_detects_and_plans_agy(tmp_path: Path):
    (tmp_path / ".gemini" / "antigravity-cli").mkdir(parents=True)
    found = connect.detect(home=tmp_path, env={}, which=lambda name: "agy.exe" if name == "agy" else None)
    assert found == ["agy"]

    def fake_runner(argv, **kwargs):
        cfg = tmp_path / ".gemini" / "config" / "mcp_config.json"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps({"mcpServers": {"sellbird": mi.server_entry()}}), encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    change = connect.plan("agy", False, home=tmp_path, env={}, which=lambda n: "agy.exe" if n == "agy" else None)
    assert change.action == "add"
    msg = mi.apply_change(change, runner=fake_runner, now=datetime(2026, 12, 20, 12, 0, 0))
    assert "Added Sellbird to Antigravity CLI" in msg
    saved = json.loads((tmp_path / ".gemini" / "config" / "mcp_config.json").read_text(encoding="utf-8"))
    assert saved["mcpServers"]["sellbird"] == mi.server_entry()
