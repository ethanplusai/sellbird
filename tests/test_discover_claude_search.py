"""Claude web search as a discovery source: the brain searches, with evidence or nothing."""

import json

import pytest

from sellbird import claude_runtime
from sellbird.collectors import discover
from sellbird.collectors.discover import PROVIDERS, ClaudeWebSearch, DiscoveryQuery, ProviderExhausted


def test_it_is_offered_and_needs_no_search_key():
    p = PROVIDERS["claude_search"]
    assert p.kind == "serp" and p.env_keys == ()
    assert p.estimate([DiscoveryQuery(term="a"), DiscoveryQuery(term="b")]) == pytest.approx(0.16)


def test_a_web_search_call_allows_only_web_search_and_the_brain_stays_tool_less():
    plain = claude_runtime.build_command("claude")
    assert plain[plain.index("--tools") + 1] == "" and "--allowedTools" not in plain
    search = claude_runtime.build_command("claude", tools="WebSearch")
    assert search[search.index("--tools") + 1] == "WebSearch"
    assert search[search.index("--allowedTools") + 1] == "WebSearch"
    for flag in ("--safe-mode", "--strict-mcp-config", "--no-session-persistence"):
        assert flag in search


def test_only_organisations_with_their_own_domain_and_a_source_page_are_kept():
    text = "Here you go:\n" + json.dumps([
        {"name": "Fund One", "domain": "https://www.fundone.vc/about", "source_url": "https://news.example/a"},
        {"name": "Fund One again", "domain": "fundone.vc", "source_url": "https://x.example"},
        {"name": "Made up", "domain": "madeup.vc", "source_url": ""},
        {"name": "No domain", "domain": "", "source_url": "https://y.example"},
        {"name": "Searched", "domain": "searched.ai", "source_url": "https://www.google.com/search?q=ai"},
        "not an object",
    ])
    out = ClaudeWebSearch().parse(text, DiscoveryQuery(term="AI funds", location="Bogotá"))
    assert [(b.domain, b.name, b.location, b.provider) for b in out] == [
        ("fundone.vc", "Fund One", "Bogotá", "claude_search")]
    assert out[0].source_url == "https://news.example/a" and out[0].website == "https://fundone.vc"


def test_an_answer_without_json_finds_nothing():
    assert ClaudeWebSearch().parse("I could not search.", DiscoveryQuery(term="x")) == []


@pytest.mark.asyncio
async def test_a_claude_error_stops_the_run_with_claude_s_words(monkeypatch):
    async def call(prompt, timeout=240.0):
        return {"is_error": True, "result": "Usage limit reached", "total_cost_usd": 0}
    monkeypatch.setattr(claude_runtime, "web_search_call", call)
    with pytest.raises(ProviderExhausted, match="Usage limit"):
        await ClaudeWebSearch().fetch(None, {}, DiscoveryQuery(term="x"))


@pytest.mark.asyncio
async def test_a_search_records_what_it_cost_and_what_it_found(monkeypatch):
    seen = {}

    async def call(prompt, timeout=240.0):
        seen["prompt"] = prompt
        return {"is_error": False, "total_cost_usd": 0.07,
                "result": '[{"name": "Acme AI", "domain": "acme.ai", "source_url": "https://a.example"},'
                          ' {"name": "Typo", "domain": "acme-typo.ai", "source_url": "https://a.example"}]'}
    monkeypatch.setattr(claude_runtime, "web_search_call", call)

    async def resolves(domain):
        return domain == "acme.ai"
    p = ClaudeWebSearch()
    monkeypatch.setattr(p, "resolves", resolves)
    out = await p.fetch(None, {}, DiscoveryQuery(term="AI startups", location="Mexico"))
    assert [b.domain for b in out] == ["acme.ai"] and p.last_cost == pytest.approx(0.07)
    assert "AI startups Mexico" in seen["prompt"] and "Never invent" in seen["prompt"]


def test_without_the_claude_cli_it_says_what_is_missing(monkeypatch):
    monkeypatch.setattr(claude_runtime, "find_claude", lambda env=None: None)
    assert ClaudeWebSearch().missing_keys({}) == ["the Claude CLI"]
    assert discover.PROVIDERS["claude_search"].configured({}) is False


@pytest.mark.asyncio
async def test_a_domain_that_does_not_exist_is_not_a_company():
    assert await ClaudeWebSearch.resolves("example.com") is True
    assert await ClaudeWebSearch.resolves("no-such-host.invalid") is False


def test_a_page_title_is_not_an_organisation():
    from sellbird.collectors.discover import ClaudeWebSearch, DiscoveryQuery
    text = ('[{"name": "AI News & Trends | Some Insight", "domain": "someinsight.example",'
            ' "source_url": "https://someinsight.example/ai"},'
            ' {"name": "Fondo Uno", "domain": "fondouno.example", "source_url": "https://list.example/vc"}]')
    found = ClaudeWebSearch().parse(text, DiscoveryQuery(term="AI funds"))
    assert [b.domain for b in found] == ["fondouno.example"]
