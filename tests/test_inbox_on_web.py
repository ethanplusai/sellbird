"""A company's inbox found elsewhere on the web when its own site prints none.

The address may be years old and the search costs credits, so these are about
what is refused (other companies, people, unverified copies) and about never
searching twice. The companies are invented.
"""

import json
from types import SimpleNamespace

import httpx
import pytest

import sellbird.agents.scout as scout_mod
import sellbird.integrations.email_finder as ef
from tests.test_company_inbox import PAGES, make_scout

ENV = SimpleNamespace(firecrawl_api_key="fc_key")
PARTS = ("owner", "office", "info")


class Settings:
    """The three state methods the search uses."""
    def __init__(self, **values):
        self.values = values

    async def get_setting(self, key, default=""):
        return self.values.get(key, default)

    async def set_setting(self, key, value):
        self.values[key] = value

    async def increment_setting(self, key):
        self.values[key] = str(int(self.values.get(key, 0)) + 1)


def serve(monkeypatch, reply):
    """Answer Firecrawl with ``reply`` (a response or a list of pages)."""
    sent = []

    def handler(request):
        sent.append(request)
        if isinstance(reply, httpx.Response):
            return reply
        return httpx.Response(200, json={"data": {"web": reply}})

    real = httpx.AsyncClient
    monkeypatch.setattr(ef.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler)))
    return sent


def page(text, url="https://directory.example/acme"):
    return {"url": url, "markdown": text}


@pytest.mark.asyncio
async def test_it_finds_the_best_inbox_and_the_page_it_is_on(monkeypatch):
    sent = serve(monkeypatch, [page("Call us or INFO@acme.com"), page("office@acme.com", "https://register.example/7")])
    assert await ef.find_inbox_on_web("www.acme.com", PARTS, ENV, Settings()) == ("office@acme.com", "https://register.example/7")
    assert sent[0].headers["authorization"] == "Bearer fc_key"
    assert json.loads(sent[0].content)["query"] == '"@acme.com"'


@pytest.mark.parametrize("text", [
    "info@acme.com.example and info@notacme.com and info@shop.acme.com",   # someone else's domain
    "jane.info@acme.com, my-info@acme.com, x.office@acme.com",             # part of a longer name
    "jane@acme.com, careers@acme.com",                                     # a person, and not an inbox we use
    "j***@acme.com", "", None,
])
@pytest.mark.asyncio
async def test_what_does_not_count(monkeypatch, text):
    serve(monkeypatch, [page(text)])
    assert await ef.find_inbox_on_web("acme.com", PARTS, ENV, Settings()) == ("", "")


@pytest.mark.asyncio
async def test_an_address_ending_a_sentence_counts(monkeypatch):
    serve(monkeypatch, [page("Write to info@acme.com.")])
    assert (await ef.find_inbox_on_web("acme.com", PARTS, ENV, Settings()))[0] == "info@acme.com"


@pytest.mark.asyncio
async def test_without_a_key_nothing_is_sent(monkeypatch):
    sent = serve(monkeypatch, [page("info@acme.com")])
    for env in (None, SimpleNamespace(), SimpleNamespace(firecrawl_api_key=" ")):
        assert await ef.find_inbox_on_web("acme.com", PARTS, env, Settings()) == ("", "")
    assert not sent


@pytest.mark.asyncio
async def test_a_domain_is_searched_once_found_or_not(monkeypatch):
    sent, state = serve(monkeypatch, []), Settings()
    for _ in range(3):
        await ef.find_inbox_on_web("acme.com", PARTS, ENV, state)
    assert len(sent) == 1


@pytest.mark.parametrize("cap, calls", [("2", 2), ("0", 0), ("rubbish", 4), ("", 4)])
@pytest.mark.asyncio
async def test_the_monthly_cap(monkeypatch, cap, calls):
    monkeypatch.setenv("FIRECRAWL_MONTHLY_SEARCHES", cap)
    sent, state = serve(monkeypatch, []), Settings()
    for i in range(4):
        await ef.find_inbox_on_web(f"co{i}.example", PARTS, ENV, state)
    assert len(sent) == calls


@pytest.mark.parametrize("reply", [httpx.Response(429), httpx.Response(402, json={"error": "fc_key"}), httpx.Response(500)])
@pytest.mark.asyncio
async def test_a_refusal_is_counted_but_the_domain_can_be_tried_again(monkeypatch, caplog, reply):
    serve(monkeypatch, reply)
    state = Settings()
    assert await ef.find_inbox_on_web("acme.com", PARTS, ENV, state) == ("", "")
    assert not any(k.startswith("web_inbox_searched") for k in state.values)
    assert [v for k, v in state.values.items() if k.startswith("firecrawl_search_count")] == ["1"]
    assert "fc_key" not in caplog.text


@pytest.mark.parametrize("reply", [httpx.Response(200, text="<html>"), httpx.Response(200, json=[]), httpx.Response(200, json={"data": None}),
                                   httpx.Response(200, json={"data": {"web": "x"}}), httpx.Response(200, json={"data": {"web": [None, 3]}})])
@pytest.mark.asyncio
async def test_odd_replies_find_nothing(monkeypatch, reply):
    serve(monkeypatch, reply)
    assert await ef.find_inbox_on_web("acme.com", PARTS, ENV, Settings()) == ("", "")


# ── In Scout ──

def scout_with(monkeypatch, pages, graded, found=("info@acme.com", "https://directory.example/acme")):
    scout = make_scout(pages)
    scout.env, scout.state, asked = ENV, Settings(), []

    async def on_web(domain, parts, env=None, state=None):
        asked.append(domain)
        return found

    async def verdict(email, env=None):
        return graded

    monkeypatch.setattr(scout_mod, "find_inbox_on_web", on_web)
    monkeypatch.setattr(scout_mod, "verify_published_address", verdict)
    return scout, asked


@pytest.mark.asyncio
async def test_scout_uses_it_when_the_site_prints_no_address(monkeypatch):
    scout, _ = scout_with(monkeypatch, {"https://acme.com": "Use our contact form"}, "verified")
    p = await scout._company_inbox_prospect("c1", "acme.com", "Acme Roofing", "Roofing")
    assert (p.email, p.email_status, p.is_company_inbox) == ("info@acme.com", "verified", True)
    assert p.source_url == "https://directory.example/acme"


@pytest.mark.parametrize("graded", ["risky", "guess", "invalid"])
@pytest.mark.asyncio
async def test_scout_drops_a_copy_that_does_not_verify(monkeypatch, graded):
    scout, _ = scout_with(monkeypatch, {"https://acme.com": "Use our contact form"}, graded)
    assert await scout._company_inbox_prospect("c1", "acme.com", "Acme Roofing", "Roofing") is None


@pytest.mark.asyncio
async def test_scout_never_searches_when_the_site_prints_one(monkeypatch):
    scout, asked = scout_with(monkeypatch, PAGES, "risky")
    p = await scout._company_inbox_prospect("c1", "acme.com", "Acme Roofing", "Roofing")
    assert p.email == "office@acme.com" and p.source_url == "https://acme.com" and not asked
