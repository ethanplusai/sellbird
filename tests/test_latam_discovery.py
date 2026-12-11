"""LATAM discovery: LATAM phones and the Apify Maps provider (no real network)."""

import json
import os
import tempfile

import httpx
import pytest
import pytest_asyncio

from sellbird.collectors import discover as D
from sellbird.config import load_config
from sellbird.phones import PhoneType, normalize_phone
from sellbird.signals import SIGNAL_CATALOG, seed_signal_catalog
from sellbird.state import StateManager

M, L, I = PhoneType.MOBILE, PhoneType.LANDLINE, PhoneType.INVALID

# Invented businesses; nothing here belongs to a real company.
ITEMS = [
    {"placeId": "plc_001", "title": "Inmobiliaria Ejemplo Uno", "address": "Calle 1 # 2-3",
     "city": "Bogotá", "website": "https://uno.example.com/", "phone": "310 555 1234",
     "categoryName": "Inmobiliaria", "totalScore": 4.5, "reviewsCount": 12,
     "url": "https://maps.example.com/1"},
    {"placeId": "plc_002", "title": "Finca Raiz Ejemplo Dos", "city": "Bogotá",
     "website": "https://dos.example.net", "phone": "(601) 744 5566"},
    {"placeId": "plc_003", "title": "Bienes Ejemplo Tres", "city": "Bogotá",
     "website": None, "phone": "+57 (320) 999-8877"},
    {"placeId": "", "title": "Sin identificador"},
]


# ---- Eval 1: phones ----
@pytest.mark.parametrize(
    ("raw", "e164", "ptype"),
    [
        ("310 555 1234", "+573105551234", M),
        ("031 6012345", "+576016012345", L),   # old dialing: 03 + area 1 -> 601
        ("+57 (320) 999-8877", "+573209998877", M),
        ("576042223344", "+576042223344", L),
        ("(601) 744 5566", "+576017445566", L),
        ("0057 315 777 8899", "+573157778899", M),
        ("3001234", None, I),
        ("+57 360 123 4567", None, I),         # 360 is not a mobile range
        ("abc", None, I),
        ("", None, I),
    ],
)
def test_colombian_phone_normalization(raw, e164, ptype):
    r = normalize_phone(raw, "CO")
    assert (r.e164, r.phone_type) == (e164, ptype)


def test_none_phone_is_invalid():
    assert normalize_phone(None).phone_type is I


# ---- Apify provider ----
def _client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def _handler(seen, items=ITEMS):
    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        path = req.url.path
        if req.method == "POST":
            return httpx.Response(201, json={"data": {
                "id": "r1", "defaultDatasetId": "d1", "status": "RUNNING"}})
        if path.endswith("/actor-runs/r1"):
            return httpx.Response(200, json={"data": {
                "id": "r1", "defaultDatasetId": "d1", "status": "SUCCEEDED"}})
        return httpx.Response(200, json=items)
    return handler


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    async def no_sleep(_s):
        return None
    monkeypatch.setattr(D.asyncio, "sleep", no_sleep)


@pytest.mark.asyncio
async def test_apify_reads_places_and_keeps_the_token_out_of_urls():
    seen = []
    p = D.PROVIDERS["apify_maps"]
    q = D.DiscoveryQuery(term="inmobiliaria", location="Chapinero, Bogotá", limit=30)
    found = await p.fetch(_client(_handler(seen)), {"apify_token": "tok_secret"}, q)
    assert [b.name for b in found] == [
        "Inmobiliaria Ejemplo Uno", "Finca Raiz Ejemplo Dos", "Bienes Ejemplo Tres"]
    assert found[0].phone == "+573105551234" and found[0].domain == "uno.example.com"
    assert found[2].has_website is False and found[2].phone == "+573209998877"
    assert found[0].external_id == "apify:plc_001"
    start = json.loads(seen[0].content)
    assert start["searchStringsArray"] == ["inmobiliaria Chapinero, Bogotá"]
    assert start["maxCrawledPlacesPerSearch"] == 30 and start["countryCode"] == "co"
    assert all("tok_secret" not in str(r.url) for r in seen)
    assert all(r.headers["authorization"] == "Bearer tok_secret" for r in seen)


@pytest.mark.asyncio
async def test_apify_retries_rate_limits_then_gives_up():
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(429)

    p = D.PROVIDERS["apify_maps"]
    with pytest.raises(RuntimeError):
        await p.fetch(_client(handler), {"apify_token": "t"},
                      D.DiscoveryQuery(term="x", location="y"))
    assert len(calls) == p.RETRIES + 1


@pytest.mark.asyncio
async def test_apify_bad_token_stops_the_run():
    p = D.PROVIDERS["apify_maps"]
    with pytest.raises(D.ProviderExhausted):
        await p.fetch(_client(lambda r: httpx.Response(401)), {"apify_token": "t"},
                      D.DiscoveryQuery(term="x", location="y"))


def test_apify_needs_a_token_and_estimates_before_spending():
    p = D.PROVIDERS["apify_maps"]
    assert p.missing_keys({"apify_token": ""}) == ["apify_token"]
    assert p.configured({"apify_token": "abc"})
    qs = [D.DiscoveryQuery(term="x", location="y", limit=30)] * 2
    assert D.estimate_cost("apify_maps", qs) == pytest.approx(0.004 * 60)


# ---- Idempotency, end to end through run_discovery ----
@pytest_asyncio.fixture
async def state():
    with tempfile.TemporaryDirectory() as tmp:
        sm = StateManager(os.path.join(tmp, "test.db"))
        await sm.init_db()
        await seed_signal_catalog(sm)
        for sig in SIGNAL_CATALOG:
            await sm.set_signal_status(sig["code"], "confirmed")
        yield sm


@pytest.mark.asyncio
async def test_running_discovery_twice_does_not_duplicate(state, monkeypatch):
    class Offline(D.ApifyMaps):
        async def _call(self, client, env, method, path, **kw):
            if method == "POST":
                return {"data": {"id": "r1", "defaultDatasetId": "d1", "status": "SUCCEEDED"}}
            return ITEMS

    monkeypatch.setitem(D.PROVIDERS, "apify_maps", Offline())
    monkeypatch.setenv("APIFY_TOKEN", "tok")
    cfg = load_config()
    q = [D.DiscoveryQuery(term="inmobiliaria", location="Bogotá", limit=10)]
    first = await D.run_discovery(state, cfg, "apify_maps", q, max_spend=5.0)
    second = await D.run_discovery(state, cfg, "apify_maps", q, max_spend=5.0)
    assert (first.new_companies, second.new_companies) == (3, 0)
    assert second.known_companies == 3


def test_colombia_eight_digit_bogota_landline():
    from sellbird.phones import PhoneType, normalize_phone
    for raw in ("+57 17454111", "1 7454111", "5717454111"):
        got = normalize_phone(raw, "CO")
        assert got.e164 == "+576017454111", raw
        assert got.phone_type is PhoneType.LANDLINE


def test_colombia_seven_digit_needs_known_city():
    from sellbird.phones import PhoneType, normalize_phone
    assert normalize_phone("6337700", "CO").phone_type is PhoneType.INVALID
    got = normalize_phone("6337700", "CO", "Chapinero, Bogot\u00e1")
    assert got.e164 == "+576016337700" and got.phone_type is PhoneType.LANDLINE
    assert normalize_phone("2223344", "CO", "Medell\u00edn").e164 == "+576042223344"
