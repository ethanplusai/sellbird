"""Nimbleway as an optional page reader for sites that block Sellbird's own fetch."""

import json
from types import SimpleNamespace

import httpx
import pytest

import sellbird.agents.scout as scout_mod
from sellbird.collectors.profile import ProfileCollector
from sellbird.integrations import nimble
from sellbird.public_http import UnsafeURLError, assert_public_url
from tests.test_scout_decision_maker import SG_CHALLENGE, site_scout

REAL_PAGE = "<html><head><title>Agencia Ejemplo</title></head><body>" + \
    "<p>Contenido real de una inmobiliaria ficticia.</p>" * 20 + "</body></html>"


def _client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    async def no_sleep(_s):
        return None
    monkeypatch.setattr(nimble.asyncio, "sleep", no_sleep)
    monkeypatch.delenv("NIMBLE_API_KEY", raising=False)


# ---- the boundary ----
@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "http://127.0.0.1:8000", "http://169.254.169.254/latest/meta-data/",
    "file:///etc/passwd", "http://10.0.0.5/", "http://192.168.1.1/",
    "http://[::1]/", "http://user:pw@example.com/", "ftp://example.com/",
    "http://localhost/", "",
])
async def test_non_public_urls_are_refused(url):
    with pytest.raises(UnsafeURLError):
        await assert_public_url(url)


@pytest.mark.asyncio
async def test_a_public_address_passes():
    await assert_public_url("https://93.184.216.34/page")


@pytest.mark.asyncio
async def test_unsafe_url_never_reaches_nimbleway(monkeypatch):
    monkeypatch.setenv("NIMBLE_API_KEY", "k")
    calls = []
    client = _client(lambda r: calls.append(r) or httpx.Response(200))
    assert await nimble.fallback_html("http://127.0.0.1:8000", client=client) == ""
    assert calls == []


@pytest.mark.asyncio
async def test_without_a_key_nothing_is_sent():
    calls = []
    client = _client(lambda r: calls.append(r) or httpx.Response(200))
    assert await nimble.fallback_html("https://93.184.216.34/", client=client) == ""
    assert calls == [] and not nimble.configured()


# ---- the call ----
@pytest.mark.asyncio
async def test_reads_html_with_the_key_in_a_header_only(monkeypatch):
    monkeypatch.setenv("NIMBLE_API_KEY", "key_secret")
    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(200, json={"data": {"html": REAL_PAGE}})

    html = await nimble.fallback_html("https://93.184.216.34/", client=_client(handler))
    assert html == REAL_PAGE
    assert seen[0].headers["authorization"] == "Bearer key_secret"
    assert "key_secret" not in str(seen[0].url)
    assert json.loads(seen[0].content)["url"] == "https://93.184.216.34/"


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [429, 500])
async def test_rate_limit_or_server_error_gives_up_quietly(monkeypatch, code):
    monkeypatch.setenv("NIMBLE_API_KEY", "k")
    calls = []
    client = _client(lambda r: calls.append(r) or httpx.Response(code))
    assert await nimble.fallback_html("https://93.184.216.34/", client=client) == ""
    assert len(calls) == nimble.RETRIES + 1


@pytest.mark.asyncio
async def test_bad_key_is_not_retried(monkeypatch):
    monkeypatch.setenv("NIMBLE_API_KEY", "k")
    calls = []
    client = _client(lambda r: calls.append(r) or httpx.Response(401))
    assert await nimble.fallback_html("https://93.184.216.34/", client=client) == ""
    assert len(calls) == 1


# ---- the hooks ----
@pytest.mark.asyncio
async def test_profile_uses_nimbleway_when_a_site_blocks_it(monkeypatch):
    async def fake(url, **kw):
        return REAL_PAGE
    monkeypatch.setattr(nimble, "fallback_html", fake)
    collector = ProfileCollector(state=None)

    class C:
        async def get(self, url):
            return SimpleNamespace(status_code=202, text=SG_CHALLENGE, headers={})

    collector._client = C()
    assert await collector._get("https://blocked.example.com") == REAL_PAGE
    assert not collector.challenged


@pytest.mark.asyncio
async def test_profile_still_reports_a_challenge_without_nimbleway(monkeypatch):
    collector = ProfileCollector(state=None)

    class C:
        async def get(self, url):
            return SimpleNamespace(status_code=202, text=SG_CHALLENGE, headers={})

    collector._client = C()
    assert await collector._get("https://blocked.example.com") == ""
    assert collector.challenged == {"blocked.example.com"}


@pytest.mark.asyncio
async def test_scout_uses_nimbleway_for_a_blocked_get(monkeypatch):
    async def fake(url, **kw):
        return REAL_PAGE
    monkeypatch.setattr(nimble, "fallback_html", fake)

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def request(self, method, url, **kw):
            return SimpleNamespace(status_code=202, text=SG_CHALLENGE, url=url)

    monkeypatch.setattr(scout_mod, "public_http_client", lambda **kw: Client())
    scout = site_scout({})
    del scout._fetch
    resp = await scout._fetch("https://blocked.example.com", retries=1)
    assert resp is not None and resp.text == REAL_PAGE
    assert not scout.challenged("blocked.example.com")


def test_phone_numbers_are_masked_in_logs():
    from sellbird.logsafety import redact
    assert redact("sent to +573001234567 ok") == "sent to +57300***4567 ok"
    assert redact("call +57 (300) 123-4567") == "call +57300***4567"
    assert redact("id 20261210 at 12:30:45") == "id 20261210 at 12:30:45"


def test_always_mode_needs_a_key_and_counts_requests(tmp_path, monkeypatch):
    from sellbird.integrations import nimble
    monkeypatch.setattr(nimble, "_usage_file", lambda: tmp_path / "u.json")
    monkeypatch.delenv("NIMBLE_API_KEY", raising=False)
    nimble.set_mode("always")
    assert not nimble.always()
    monkeypatch.setenv("NIMBLE_API_KEY", "k")
    assert nimble.always()
    nimble.set_mode("fallback")
    assert not nimble.always()
    assert nimble.usage()["total_calls"] == 0
    nimble._record(True)
    nimble._record(False)
    got = nimble.usage()
    assert got["today"] == {"calls": 2, "ok": 1} and got["total_calls"] == 2
