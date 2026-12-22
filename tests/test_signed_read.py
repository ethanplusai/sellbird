"""A site behind a bot wall is read by the fleet's verified bot (TibiOSBot) instead."""

import httpx
import pytest

import sellbird.agents.scout as scout_mod
from sellbird.agents.scout import Scout, signed_reader

WALL = "<html><title>Just a moment...</title>cf-browser-verification challenge-platform</html>"
TEAM = "<html><h2>Team</h2><p>Ana Ruiz, Managing Partner</p></html>"


def test_the_reader_is_the_brain_s_own_fleet_gateway(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://gw.example/fleet/net1/")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "tok")
    assert signed_reader() == ("https://gw.example/fleet/net1/v1/page", "tok")
    for base in ("https://api.anthropic.com", "http://gw.example/fleet/net1", ""):
        monkeypatch.setenv("ANTHROPIC_BASE_URL", base)
        assert signed_reader() == ("", "")


class FakeClient:
    def __init__(self, routes, seen):
        self.routes, self.seen = routes, seen

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def request(self, method, url, json=None, headers=None):
        return httpx.Response(403, text=WALL, request=httpx.Request(method, url))

    async def post(self, url, json=None, headers=None):
        self.seen.append((url, json, headers))
        return self.routes(url, json)


def _scout(monkeypatch, door_answer):
    seen = []
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://gw.example/fleet/net1")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "tok")
    monkeypatch.setattr(scout_mod, "public_http_client", lambda **kw: FakeClient(None, seen))
    monkeypatch.setattr(scout_mod.httpx, "AsyncClient", lambda **kw: FakeClient(door_answer, seen))
    scout = Scout.__new__(Scout)
    scout._challenged = set()
    return scout, seen


@pytest.mark.asyncio
async def test_a_bot_wall_is_read_signed_through_the_fleet(monkeypatch):
    scout, seen = _scout(monkeypatch, lambda url, body: httpx.Response(
        200, json={"status": "ok", "html": TEAM, "url": body["url"]}))
    resp = await scout._fetch("https://fund.example/team")
    assert resp is not None and resp.status_code == 200 and "Ana Ruiz" in resp.text
    assert seen == [("https://gw.example/fleet/net1/v1/page", {"url": "https://fund.example/team"},
                     {"x-api-key": "tok"})]
    assert scout._challenged == set()


@pytest.mark.asyncio
async def test_when_the_fleet_cannot_read_it_either_the_site_stays_walled(monkeypatch):
    scout, _ = _scout(monkeypatch, lambda url, body: httpx.Response(429, json={"error": "limit"}))
    assert await scout._fetch("https://fund.example/team") is None
    assert scout._challenged == {"fund.example"}
