"""A Gmail sign-in refresh that can't reach Google sends nothing, so the
email stays approved and is tried again, instead of being marked failed."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest

import sellbird.integrations.gmail as gmail
from sellbird.integrations.mail_provider import SendResult


def _provider(handler):
    config = SimpleNamespace(persona=SimpleNamespace(
        name='Synthetic', email='sender@example.invalid'))
    env = SimpleNamespace(gmail_client_id='id', gmail_client_secret='secret')
    tokens = SimpleNamespace(load=lambda: {'refresh_token': 'synthetic'})
    return gmail.GmailProvider(config, env, httpx.MockTransport(handler), tokens=tokens)


def _no_send(request):
    if request.url.host == 'gmail.googleapis.com':
        pytest.fail('nothing may be sent without a token')


@pytest.mark.asyncio
async def test_refresh_connect_timeout_is_retry_later_and_sends_nothing():
    def respond(request):
        _no_send(request)
        raise httpx.ConnectTimeout('synthetic', request=request)
    result = await _provider(respond).send_email('recipient@example.invalid', 'Hi', 'Hello')
    assert not result.ok and result.retry_later and not result.uncertain
    assert 'tries again next cycle' in result.error


@pytest.mark.asyncio
async def test_refresh_server_error_is_retry_later():
    def respond(request):
        _no_send(request)
        return httpx.Response(503, json={})
    result = await _provider(respond).send_email('recipient@example.invalid', 'Hi', 'Hello')
    assert not result.ok and result.retry_later and not result.uncertain


@pytest.mark.asyncio
async def test_google_rejecting_the_sign_in_is_not_retry_later():
    def respond(request):
        _no_send(request)
        return httpx.Response(400, json={'error': 'invalid_grant'})
    result = await _provider(respond).send_email('recipient@example.invalid', 'Hi', 'Hello')
    assert not result.ok and not result.retry_later


@pytest.mark.asyncio
async def test_sender_keeps_retry_later_row_approved_and_moves_send_at(monkeypatch, tmp_path):
    from tests.test_codex_e2e import Harness, _approved_item
    harness = Harness(monkeypatch, tmp_path, provider='claude', model='')
    await harness.state.init_db()
    await _approved_item(harness.state)

    async def fail(*a, **k):
        return SendResult(ok=False, retry_later=True,
                          error="couldn't reach Google (ConnectTimeout); Sellbird tries again next cycle.")
    harness.mail.send_email = fail
    await harness.run_cycles(1)
    assert await harness.state.get_outbox(status='failed') == []
    rows = await harness.state.get_outbox(status='approved')
    assert len(rows) == 1
    send_at = datetime.fromisoformat(rows[0]['send_at'])
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    assert now < send_at <= now + timedelta(minutes=16)
