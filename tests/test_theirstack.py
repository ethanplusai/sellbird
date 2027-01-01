"""TheirStack discovery: companies found by the jobs they advertise.

One credit per job returned, so most of these are about not paying for what
adds nothing: the same company in forty cities, a page that repeats, a run
past its budget. The companies are invented.
"""

import json
import os
import tempfile

import httpx
import pytest
import pytest_asyncio

from sellbird.collectors import discover as D
from sellbird.config import EnvConfig, load_config
from sellbird.signals import SIGNAL_CATALOG, seed_signal_catalog
from sellbird.state import StateManager

ENV = {"theirstack_api_key": "ts_key"}


def _client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def _job(name="Birch Lane Bakery", domain="birchlane.example", title="Web Developer", **extra):
    return {"company": name, "company_domain": domain, "job_title": title, "location": "Denver, CO",
            "date_posted": "2026-12-28", "url": f"https://jobs.example/{domain or name}/{title}".replace(" ", "-"),
            "company_object": {"industry": "Food Production", "employee_count": 24}, **extra}


def _query(**kw):
    return D.DiscoveryQuery(**{"term": "web developer", "limit": 10, "preset": "hiring", **kw})


@pytest.fixture
def provider():
    p = D.TheirStack()
    p.last_cost, p.remaining_budget = 0.0, 100.0
    return p


@pytest.fixture
def config():
    c = load_config()
    c.icp.hiring_signals = ["Web Developer", "Head of Growth"]
    c.icp.company_size = "10-200 employees"
    return c


@pytest_asyncio.fixture
async def state():
    with tempfile.TemporaryDirectory() as tmp:
        sm = StateManager(os.path.join(tmp, "test.db"))
        await sm.init_db()
        await seed_signal_catalog(sm)
        for sig in SIGNAL_CATALOG:
            await sm.set_signal_status(sig["code"], "confirmed")
        yield sm


# ── Queries ──

def test_it_searches_roles_not_industries(config):
    queries = D.build_queries(config, limit=25, provider_key="theirstack")
    assert [q.term for q in queries] == ["web developer", "head of growth"]
    assert {(q.location, q.limit, q.preset, q.company_size) for q in queries} == {("", 25, "hiring", "10-200 employees")}
    assert [q.location for q in D.build_queries(config, cities=["Denver, CO"], provider_key="theirstack")] == ["Denver, CO"] * 2


def test_other_providers_still_get_their_own_queries(config):
    assert D.build_queries(config, provider_key="serper") == D.build_queries(config)


def test_which_presets_it_runs(config):
    assert D.preset_problem("", "theirstack", config=config) is None
    assert D.preset_problem("hiring", "theirstack", config=config) is None
    assert "theirstack" in D.preset_problem("yc", "theirstack", config=config)
    config.icp.hiring_signals, config.icp.titles = [], []
    assert "icp.hiring_signals" in D.preset_problem("", "theirstack", config=config)


@pytest.mark.parametrize("text, expected", [
    ("10-200 employees", (10, 200)), ("1,000 to 5,000", (1000, 5000)), ("50+ people", (50, None)),
    ("more than 20", (20, None)), ("up to 50", (None, 50)), ("small teams", (None, None)), ("", (None, None)),
])
def test_company_size_range(text, expected):
    assert D.company_size_range(text) == expected


def test_the_estimate_is_every_job_at_the_dearest_price(provider):
    assert provider.estimate([_query(limit=25), _query(limit=25)]) == pytest.approx(50 * 19 / 1500)


# ── Requests and results ──

@pytest.mark.asyncio
async def test_the_request_and_the_company_it_returns(provider):
    def handler(request):
        assert request.headers["authorization"] == "Bearer ts_key"
        body = json.loads(request.content)
        assert body["job_title_or"] == ["web developer"]
        assert body["company_type"] == "direct_employer"
        assert body["job_country_code_or"] == ["US"]
        # Unknown sizes are kept: small companies often have none.
        assert (body["min_employee_count_or_null"], body["max_employee_count_or_null"]) == (10, 200)
        return httpx.Response(200, json={"data": [_job()]})

    async with _client(handler) as client:
        [biz] = await provider.fetch(client, ENV, _query(company_size="10-200 employees"))
    assert (biz.name, biz.domain, biz.website) == ("Birch Lane Bakery", "birchlane.example", "https://birchlane.example")
    assert (biz.category, biz.has_website, biz.rank) == ("Food Production", True, None)
    assert biz.roles == ("Web Developer · Denver, CO · posted 2026-12-28",)
    assert biz.source_url.startswith("https://jobs.example/")


@pytest.mark.asyncio
async def test_a_company_without_a_domain_is_kept_and_not_called_websiteless(provider):
    async with _client(lambda r: httpx.Response(200, json={"data": [_job(name="Otter & Pine, Inc.", domain=None)]})) as client:
        [biz] = await provider.fetch(client, ENV, _query())
    assert biz.identity() == "theirstack:otter-pine-inc"
    assert biz.has_website is None


@pytest.mark.asyncio
async def test_a_place_is_looked_up_once_and_searched_by_id(provider):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == "/v0/catalog/locations":
            assert request.url.params["name"] == "Denver, CO"
            return httpx.Response(200, json=[{"id": 42, "name": "Denver"}])
        body = json.loads(request.content)
        assert body["job_location_or"] == [{"id": 42}] and "job_country_code_or" not in body
        return httpx.Response(200, json={"data": []})

    async with _client(handler) as client:
        await provider.fetch(client, ENV, _query(location="Denver, CO"))
        await provider.fetch(client, ENV, _query(location="Denver, CO"))
    assert seen.count("/v0/catalog/locations") == 1


@pytest.mark.asyncio
async def test_an_unknown_place_is_an_error_not_a_nationwide_search(provider):
    async with _client(lambda r: httpx.Response(200, json=[])) as client:
        with pytest.raises(RuntimeError, match="doesn't know the place 'Nowhere'"):
            await provider.fetch(client, ENV, _query(location="Nowhere"))


@pytest.mark.parametrize("bad", [None, [], "text", {"company": "No Title Ltd"}, {"job_title": "No Company"},
                                 {"company": 7, "job_title": ["x"], "company_object": "y"}])
@pytest.mark.asyncio
async def test_unreadable_jobs_are_skipped(provider, bad):
    async with _client(lambda r: httpx.Response(200, json={"data": [bad, _job()]})) as client:
        assert [b.domain for b in await provider.fetch(client, ENV, _query())] == ["birchlane.example"]


# ── Credits ──

@pytest.mark.asyncio
async def test_each_page_leaves_out_the_companies_already_found(provider):
    """One company advertising in forty cities must not use up the run."""
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        if len(bodies) == 1:
            return httpx.Response(200, json={"data": [_job(location=f"City {i}") for i in range(10)]})
        return httpx.Response(200, json={"data": [_job("Juniper Dental", "juniper.example")]})

    async with _client(handler) as client:
        out = await provider.fetch(client, ENV, _query(limit=40))
    assert [b.domain for b in out] == ["birchlane.example", "juniper.example"]
    assert len(out[0].roles) == 10
    assert "company_domain_not" not in bodies[0]
    assert bodies[1]["company_domain_not"] == ["birchlane.example"]
    assert bodies[1]["company_name_not"] == ["Birch Lane Bakery"]
    assert all(b["page"] == 0 for b in bodies)


@pytest.mark.asyncio
async def test_a_page_that_adds_no_company_ends_the_search(provider):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(200, json={"data": [_job() for _ in range(10)]})

    async with _client(handler) as client:
        await provider.fetch(client, ENV, _query(limit=100))
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_the_limit_is_jobs_never_more(provider):
    sizes = []

    def handler(request):
        size = json.loads(request.content)["limit"]
        sizes.append(size)
        n = len(sizes)
        return httpx.Response(200, json={"data": [_job(f"Co {n}-{i}", f"co{n}-{i}.example") for i in range(size)]})

    async with _client(handler) as client:
        assert len(await provider.fetch(client, ENV, _query(limit=25))) == 25
    assert sizes == [10, 10, 5]


@pytest.mark.parametrize("headers, credits", [({}, 1), ({"X-Credits-Charged": "0"}, 0), ({"X-Credits-Charged": "nan"}, 1),
                                             ({"X-Credits-Charged": "-5"}, 1), ({"X-Credits-Charged": "x"}, 1)])
@pytest.mark.asyncio
async def test_the_cost_is_what_was_charged(provider, headers, credits):
    async with _client(lambda r: httpx.Response(200, json={"data": [_job()]}, headers=headers)) as client:
        await provider.fetch(client, ENV, _query())
    assert provider.last_cost == pytest.approx(credits * 19 / 1500)


@pytest.mark.asyncio
async def test_it_stops_before_a_page_it_cannot_afford(provider):
    provider.remaining_budget = 10 * 19 / 1500
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(200, json={"data": [_job(f"Co {i}", f"co{i}.example") for i in range(10)]})

    async with _client(handler) as client:
        assert len(await provider.fetch(client, ENV, _query(limit=50))) == 10
    assert len(calls) == 1 and provider.stop_reason == "budget reached"


# ── Failures ──

@pytest.mark.parametrize("status, words", [(401, "THEIRSTACK_API_KEY"), (402, "credits are used up"), (403, "access refused")])
@pytest.mark.asyncio
async def test_account_errors_stop_the_run_without_echoing_the_reply(provider, status, words):
    async with _client(lambda r: httpx.Response(status, json={"error": "secret ts_key"})) as client:
        with pytest.raises(D.ProviderExhausted, match=words) as e:
            await provider.fetch(client, ENV, _query())
    assert "ts_key" not in str(e.value)


@pytest.mark.asyncio
async def test_a_short_rate_limit_is_waited_out_once(provider, monkeypatch):
    waits, replies = [], [httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200, json={"data": [_job()]})]

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr(D.asyncio, "sleep", sleep)
    async with _client(lambda r: replies.pop(0)) as client:
        assert len(await provider.fetch(client, ENV, _query())) == 1
    assert waits == [7.0]


@pytest.mark.parametrize("retry_after", ["3000", "inf", "nan"])
@pytest.mark.asyncio
async def test_a_long_rate_limit_stops_the_run(provider, monkeypatch, retry_after):
    async def sleep(seconds):
        raise AssertionError("should not wait")

    monkeypatch.setattr(D.asyncio, "sleep", sleep)
    async with _client(lambda r: httpx.Response(429, headers={"Retry-After": retry_after})) as client:
        with pytest.raises(D.ProviderExhausted, match="rate limit"):
            await provider.fetch(client, ENV, _query())


@pytest.mark.asyncio
async def test_jobs_already_paid_for_survive_a_later_failure(provider):
    replies = [httpx.Response(200, json={"data": [_job(f"Co {i}", f"co{i}.example") for i in range(10)]}), httpx.Response(402)]
    async with _client(lambda r: replies.pop(0)) as client:
        assert len(await provider.fetch(client, ENV, _query(limit=20))) == 10
    assert "credits are used up" in provider.stop_reason and provider.last_error


@pytest.mark.parametrize("reply", [httpx.Response(200, text="<html>"), httpx.Response(200, json=[]),
                                   httpx.Response(200, json={"data": "x"}), httpx.Response(500)])
@pytest.mark.asyncio
async def test_a_bad_reply_is_an_error_not_an_empty_market(provider, reply):
    async with _client(lambda r: reply) as client:
        with pytest.raises(RuntimeError, match="TheirStack"):
            await provider.fetch(client, ENV, _query())


# ── The whole run ──

@pytest.mark.asyncio
async def test_a_run_records_each_role_once_with_its_posting(state, config, monkeypatch):
    def handler(request):
        role = json.loads(request.content)["job_title_or"][0]
        both = _job(title="Head of Growth and Web Developer")
        return httpx.Response(200, json={"data": [both] + ([_job()] if role == "web developer" else [])})

    real = httpx.AsyncClient
    monkeypatch.setattr("sellbird.config.load_env", lambda: EnvConfig(theirstack_api_key="ts_key"))
    monkeypatch.setattr(D.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler)))
    queries = D.build_queries(config, limit=10, provider_key="theirstack")
    report = await D.run_discovery(state, config, "theirstack", queries)
    assert not report.errors and report.new_companies == 1

    company = await state.get_company_by_domain("birchlane.example")
    assert company.source == "discover:theirstack"
    async with state._connect() as db:
        async with db.execute("SELECT value_text, evidence_url FROM observations WHERE signal_code = 'HIRING_ROLE'") as cur:
            rows = await cur.fetchall()
    assert sorted(r[0].split(" · ")[0] for r in rows) == ["Head of Growth and Web Developer", "Web Developer"]
    assert all(r[1].startswith("https://jobs.example/") for r in rows)


@pytest.mark.asyncio
async def test_an_estimate_over_the_cap_spends_nothing(state, config, monkeypatch):
    monkeypatch.setattr("sellbird.config.load_env", lambda: EnvConfig(theirstack_api_key="ts_key"))
    report = await D.run_discovery(state, config, "theirstack", max_spend=1.0)   # 2 roles x 100 jobs
    assert report.stopped == "over budget" and report.actual_cost == 0
