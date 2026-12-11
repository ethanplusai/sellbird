"""Tests for the Google Gemini API brain provider (sellbird/gemini.py + wiring)."""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest
import pytest_asyncio
import yaml
from fastapi.testclient import TestClient

import sellbird.brain as brain_mod
import sellbird.dashboard as dash
import sellbird.gemini as gemini_mod
from sellbird.brain import Brain
from sellbird.config import BrainConfig, SellbirdConfig, load_env
from sellbird.gemini import (
    DEFAULT_MODEL,
    GEMINI_API_BASE,
    GeminiClient,
    GeminiError,
    GeminiQuotaClient,
    GeminiResult,
    validate_model_name,
)
from sellbird.state import StateManager

BASE = {
    "persona": {"name": "Alex", "company": "Acme", "role": "BD", "email": "alex@acme.example",
                "linkedin": "", "tone": "direct"},
    "product": {"name": "Widget", "description": "Test widget", "pricing": "$10",
                "key_benefits": [], "objection_responses": {}},
    "icp": {"industries": [], "company_size": "", "titles": [], "geography": []},
}


@pytest_asyncio.fixture
async def state():
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = StateManager(os.path.join(tmpdir, "test.db"))
        await sm.init_db()
        yield sm


@pytest.fixture
def dash_client(monkeypatch, tmp_path):
    db = tmp_path / "sellbird.db"
    asyncio.run(StateManager(str(db)).init_db())
    monkeypatch.setattr(dash, "DB_PATH", db)
    monkeypatch.setattr(dash, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(dash, "_quota_clients", {})
    dash.token_store.configure(tmp_path / "data" / "dashboard-token")
    token = dash.token_store.get()
    with TestClient(dash.app, base_url="http://127.0.0.1:5555",
                    headers={"Authorization": f"Bearer {token}"}) as c:
        c.db_path = db
        c.env_file = tmp_path / ".env"
        yield c


# ── config & model validation ──


def test_gemini_brain_config_and_env(monkeypatch):
    cfg = BrainConfig(provider=" Gemini ", model="gemini-pro-latest")
    assert cfg.provider == "gemini" and cfg.model == "gemini-pro-latest"
    assert SellbirdConfig(**BASE, brain={"provider": "gemini"}).brain.provider == "gemini"

    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert load_env().gemini_api_key == "test-gemini-key"


def test_gemini_model_validation_blocks_path_and_query_injection():
    assert validate_model_name("") == DEFAULT_MODEL
    assert validate_model_name("gemini-3.5-flash-lite") == "gemini-3.5-flash-lite"
    for bad in ("../models/other", "gemini?key=x", "gemini#frag", "models/gemini", "bad model"):
        with pytest.raises(GeminiError) as exc:
            validate_model_name(bad)
        assert exc.value.kind == "setup" and exc.value.retryable is False


# ── GeminiClient REST adapter ──


@pytest.mark.asyncio
async def test_gemini_missing_key_fails_without_http(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(gemini_mod, "PROJECT_ROOT", tmp_path)

    async def no_http(*a, **k):
        raise AssertionError("must not call network when key is missing")

    monkeypatch.setattr(httpx.AsyncClient, "post", no_http)
    monkeypatch.setattr(httpx.AsyncClient, "get", no_http)

    client = GeminiClient()
    with pytest.raises(GeminiError) as exc:
        await client.preflight()
    assert exc.value.kind == "auth" and exc.value.retryable is False

    with pytest.raises(GeminiError) as exc:
        await client.run("hello")
    assert exc.value.kind == "auth" and exc.value.retryable is False


@pytest.mark.asyncio
async def test_gemini_run_is_toolless_sends_key_in_header_and_strips_thoughts(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key-xyz")
    captured = {}

    async def fake_post(self, url, *, headers=None, json=None, **kwargs):
        captured["url"] = url
        captured["headers"] = dict(headers or {})
        captured["json"] = json
        return httpx.Response(200, json={
            "candidates": [{
                "finishReason": "STOP",
                "content": {
                    "parts": [
                        {"thought": True, "text": "private chain of thought"},
                        {"text": '{"decision": "write"}'},
                    ]
                },
            }],
            "modelVersion": "gemini-3.5-flash-lite",
            "usageMetadata": {
                "promptTokenCount": 120,
                "candidatesTokenCount": 15,
                "cachedContentTokenCount": 30,
            },
        })

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    client = GeminiClient("gemini-3.5-flash-lite")
    res = await client.run("Decide next step", expect_json=True)

    assert captured["url"] == f"{GEMINI_API_BASE}/models/gemini-3.5-flash-lite:generateContent"
    assert "secret-key-xyz" not in captured["url"]
    assert captured["headers"]["x-goog-api-key"] == "secret-key-xyz"
    # Tool-less security invariant
    assert "tools" not in captured["json"]
    assert "toolConfig" not in captured["json"]
    assert captured["json"]["generationConfig"] == {"responseMimeType": "application/json"}

    assert res.text == '{"decision": "write"}'
    assert res.model == "gemini-3.5-flash-lite"
    assert res.usage == {
        "input_tokens": 120,
        "output_tokens": 15,
        "cache_read_tokens": 30,
        "cache_creation_tokens": 0,
    }


@pytest.mark.asyncio
async def test_gemini_preflight_checks_model_without_prompt(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key-xyz")
    captured = {}

    async def fake_get(self, url, *, headers=None, **kwargs):
        captured["url"] = url
        captured["headers"] = dict(headers or {})
        return httpx.Response(200, json={"name": "models/gemini-3.5-flash-lite"})

    async def no_post(*a, **k):
        raise AssertionError("preflight must not send a generateContent prompt")

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    monkeypatch.setattr(httpx.AsyncClient, "post", no_post)

    info = await GeminiClient("gemini-3.5-flash-lite").preflight()
    assert info["name"] == "models/gemini-3.5-flash-lite"
    assert captured["url"] == f"{GEMINI_API_BASE}/models/gemini-3.5-flash-lite"
    assert captured["headers"]["x-goog-api-key"] == "secret-key-xyz"


@pytest.mark.asyncio
@pytest.mark.parametrize("status, body, expected_kind, expected_retryable", [
    (401, {"error": {"message": "API key secret-key-xyz invalid"}}, "auth", False),
    (403, {"error": {"message": "Permission denied"}}, "auth", False),
    (400, {"error": {"message": "API key not valid. Please pass a valid API key."}}, "auth", False),
    (404, {"error": {"message": "Model not found"}}, "setup", False),
    (429, {"error": {"message": "Resource exhausted"}}, "usage_limit", True),
    (503, {"error": {"message": "Service unavailable"}}, "api", True),
])
async def test_gemini_http_error_classification_and_key_redaction(
    monkeypatch, status, body, expected_kind, expected_retryable
):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key-xyz")
    monkeypatch.setattr(
        httpx.AsyncClient, "post", AsyncMock(return_value=httpx.Response(status, json=body))
    )
    with pytest.raises(GeminiError) as exc:
        await GeminiClient().run("hi")
    assert exc.value.kind == expected_kind
    assert exc.value.retryable is expected_retryable
    assert "secret-key-xyz" not in str(exc.value)


@pytest.mark.asyncio
async def test_gemini_blocked_prompt_and_safety_finish(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key-xyz")
    monkeypatch.setattr(
        httpx.AsyncClient, "post",
        AsyncMock(return_value=httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})),
    )
    with pytest.raises(GeminiError) as exc:
        await GeminiClient().run("hi")
    assert "SAFETY" in str(exc.value) and exc.value.retryable is False

    monkeypatch.setattr(
        httpx.AsyncClient, "post",
        AsyncMock(return_value=httpx.Response(200, json={
            "candidates": [{"finishReason": "SAFETY", "content": {"parts": []}}]
        })),
    )
    with pytest.raises(GeminiError) as exc:
        await GeminiClient().run("hi")
    assert "finishReason=SAFETY" in str(exc.value)


# ── Brain wiring ──


class _StubGemini:
    def __init__(self, outcomes):
        self.model = DEFAULT_MODEL
        self.outcomes = list(outcomes)
        self.calls = 0
        self.preflight_outcomes = []
        self.preflights = 0
        self.fp = (DEFAULT_MODEL, "key-v1")

    def fingerprint(self):
        return self.fp

    async def preflight(self):
        self.preflights += 1
        if self.preflight_outcomes:
            outcome = self.preflight_outcomes.pop(0)
            if outcome is not None:
                raise outcome
        return {"name": f"models/{self.model}"}

    async def run(self, prompt, *, expect_json=False, timeout=300.0, skip_if=None):
        if skip_if and skip_if():
            raise GeminiError(skip_if(), kind="paused", retryable=False)
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


def _gemini_brain(state, outcomes, model=""):
    brain = Brain(state, BrainConfig(provider="gemini", model=model))
    brain.gemini = _StubGemini(outcomes)
    return brain


@pytest.mark.asyncio
async def test_gemini_brain_never_touches_claude_and_records_usage(state, monkeypatch):
    async def no_claude(*a, **k):
        raise AssertionError("Gemini brain must not run Claude CLI")

    monkeypatch.setattr(brain_mod.asyncio, "create_subprocess_exec", no_claude)
    result = GeminiResult(
        text="hello from gemini",
        model="gemini-3.5-flash-lite",
        duration_ms=420,
        usage={"input_tokens": 50, "output_tokens": 12, "cache_read_tokens": 0,
               "cache_creation_tokens": 0},
    )
    brain = _gemini_brain(state, [result])
    assert isinstance(brain.quota, GeminiQuotaClient)
    assert await brain.think("hi", agent="writer", task="draft") == "hello from gemini"

    assert await state.get_usage_today("gemini") == 1
    assert await state.get_usage_today("claude") == 0
    assert await state.get_usage_today("codex") == 0
    rows = await state.usage_by_provider(days=1)
    assert len(rows) == 1 and rows[0]["provider"] == "gemini" and rows[0]["output_tokens"] == 12


@pytest.mark.asyncio
async def test_gemini_think_json_and_retries(state, monkeypatch):
    monkeypatch.setattr(brain_mod, "RETRY_BASE_DELAY", 0)
    err = GeminiError("503", kind="api", retryable=True)
    brain = _gemini_brain(state, [err, GeminiResult(text='{"intent": "interested"}', model=DEFAULT_MODEL)])
    assert await brain.think_json("classify") == {"intent": "interested"}
    assert brain.gemini.calls == 2


@pytest.mark.asyncio
async def test_gemini_pause_sticky_until_key_changes_and_budget_isolated(state):
    brain = _gemini_brain(state, [])
    brain.gemini.preflight_outcomes = [GeminiError("missing key", kind="auth"), None]

    assert await brain.preflight() == "missing key"
    assert await brain.preflight() == "missing key"  # cached: no second preflight
    assert brain.gemini.preflights == 1
    stored = json.loads(await state.get_setting(brain_mod.BRAIN_STATUS_KEY))
    assert stored["provider"] == "gemini" and stored["status"] == "paused"

    brain.gemini.fp = (DEFAULT_MODEL, "key-v2")
    assert await brain.preflight() == ""
    assert brain.gemini.preflights == 2
    assert json.loads(await state.get_setting(brain_mod.BRAIN_STATUS_KEY))["status"] == "ok"

    # Claude/Codex calls never count against Gemini's budget
    for _ in range(3):
        await state.increment_usage(provider="claude")
        await state.increment_usage(provider="codex")
    assert await brain.is_within_budget(max_daily_calls=2, max_percent=80) is True
    await state.increment_usage(provider="gemini")
    await state.increment_usage(provider="gemini")
    assert await brain.is_within_budget(max_daily_calls=2, max_percent=80) is False


@pytest.mark.asyncio
async def test_gemini_rate_limit_pauses_after_retries(state, monkeypatch):
    monkeypatch.setattr(brain_mod, "RETRY_BASE_DELAY", 0)
    err = GeminiError("429", kind="usage_limit", retryable=True)
    brain = _gemini_brain(state, [err, err])
    assert await brain.think("hi", max_retries=1) == ""
    assert "usage limit" in brain.paused_reason.lower()
    assert await brain.is_within_budget(max_daily_calls=100, max_percent=80) is False


@pytest.mark.asyncio
async def test_gemini_cancellation_propagates(state):
    brain = _gemini_brain(state, [asyncio.CancelledError()])
    with pytest.raises(asyncio.CancelledError):
        await brain.think("hi")


# ── CLI, trainer, setup & dashboard ──


def test_cli_train_supports_gemini_provider(monkeypatch):
    import sellbird.cli as cli
    import sellbird.config as config_mod
    import sellbird.trainer as trainer_mod

    seen = {}

    class FakeTrainer:
        def __init__(self, brain_config=None):
            seen["config"] = brain_config

        async def train(self, url, max_pages=100):
            seen["url"] = url

    monkeypatch.setattr(trainer_mod, "Trainer", FakeTrainer)
    monkeypatch.setattr(config_mod, "load_brain_config", lambda: BrainConfig())

    args = type("A", (), {
        "url": "acme.example", "max_pages": 5, "provider": "gemini",
        "model": "gemini-pro-latest", "reasoning_effort": None,
    })()
    cli.cmd_train(args)
    assert seen["config"] == BrainConfig(provider="gemini", model="gemini-pro-latest")


@pytest.mark.asyncio
async def test_setup_gemini_does_not_require_claude(monkeypatch, tmp_path):
    import sellbird.setup as setup_mod

    monkeypatch.setattr(setup_mod, "_check_claude_cli", lambda: False)
    monkeypatch.setattr(setup_mod, "StateManager", lambda: StateManager(str(tmp_path / "s.db")))
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    async def ready(self):
        assert self.provider == "gemini"
        return ""

    monkeypatch.setattr(brain_mod.Brain, "preflight", ready)
    answers = iter(["gemini", ""])
    monkeypatch.setattr(setup_mod, "_ask", lambda prompt, default="", required=True, secret=False: next(answers) or default)
    wizard = setup_mod.SetupWizard()
    await wizard._check_prerequisites()
    assert wizard.brain_config == BrainConfig(provider="gemini", model=DEFAULT_MODEL)


def test_dashboard_gemini_stats_usage_and_env(dash_client, monkeypatch):
    monkeypatch.setattr(dash, "_active_brain", lambda: BrainConfig(provider="gemini", model="gemini-3.5-flash-lite"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    assert dash_client.get("/api/settings").json()["gemini_api_key_set"] is False
    resp = dash_client.post("/api/settings/env", json={"GEMINI_API_KEY": "my-test-key"})
    assert resp.status_code == 200 and resp.json()["success"] is True
    assert dash_client.get("/api/settings").json()["gemini_api_key_set"] is True
    assert "GEMINI_API_KEY=my-test-key" in dash_client.env_file.read_text(encoding="utf-8")

    asyncio.run(StateManager(str(dash_client.db_path)).increment_usage(provider="gemini"))
    stats = dash_client.get("/api/stats").json()
    assert stats["brain_provider"] == "gemini"
    assert stats["gemini_calls_today"] == 1

    usage = dash_client.get("/api/usage").json()
    assert usage["provider"] == "gemini" and usage["quota_provider"] == "gemini"
    assert usage["quota"] is None


def test_cli_status_check_and_usage_for_gemini(monkeypatch, tmp_path, capsys):
    import sellbird.cli as cli
    import sellbird.config as config_mod
    import sellbird.state as state_mod

    db = str(tmp_path / "g.db")
    monkeypatch.setattr(state_mod, "StateManager", lambda: StateManager(db))
    monkeypatch.setattr(
        config_mod, "load_brain_config",
        lambda: BrainConfig(provider="gemini", model="gemini-3.5-flash-lite"),
    )

    async def ready(self):
        return ""

    monkeypatch.setattr(brain_mod.Brain, "preflight", ready)
    cli.cmd_status(type("A", (), {"check": True})())
    out = capsys.readouterr().out
    assert "Gemini calls today:   0" in out
    assert "Gemini (gemini-3.5-flash-lite) ready" in out

    cli.cmd_usage(type("A", (), {"days": 30})())
    usage_out = capsys.readouterr().out
    assert "Gemini Usage" in usage_out and "API-key billing" in usage_out
