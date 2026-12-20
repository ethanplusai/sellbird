"""Finding new prospects for one campaign: a planner, the Scout and two judges
that must both agree, and only verified, new, never-suppressed people join the
campaign, which goes back to draft so its first emails wait in the Outbox."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

import sellbird.dashboard as dash
from sellbird.agents.prospect_hunt import ProspectHunt
from sellbird.dashboard_auth import load_or_create_token
from sellbird.models.campaign import Campaign, EmailStep
from sellbird.models.prospect import Prospect
from sellbird.state import StateManager

ORIGIN = "http://127.0.0.1:5555"


def run(c):
    return asyncio.run(c)


@pytest.fixture
def state(tmp_path):
    s = StateManager(db_path=str(tmp_path / "sellbird.db"))
    run(s.init_db())
    return s


async def _campaign(state, status="active", ids=()):
    return await state.add_campaign(Campaign(
        id="", name="Clínicas", channel="email", prospect_ids=list(ids), status=status,
        sequence=[EmailStep(step=1, subject="Hola {{first_name}}", body="Te escribo por…",
                            delay_days=0)]))


class FakeBrain:
    """Planner and judges answer from tables; every prompt is kept."""

    def __init__(self, fit_no=(), market_no=(), queries=None):
        self.prompts: list[tuple[str, str]] = []
        self.fit_no, self.market_no = set(fit_no), set(market_no)
        self.queries = queries or [["clínicas dentales Madrid"], ["clínicas dentales Valencia"]]
        self.last_reply_empty = False

    async def think_json(self, prompt, session_id=None, agent="", task=""):
        self.prompts.append((task, prompt))
        if task == "plan":
            n = sum(1 for t, _ in self.prompts if t == "plan") - 1
            qs = self.queries[min(n, len(self.queries) - 1)]
            return {"audience": "Clínicas dentales privadas en España", "queries": qs}
        no = self.fit_no if task == "judge_fit" else self.market_no
        domains = [line.split("domain: ")[1].split()[0]
                   for line in prompt.splitlines() if line.startswith("- domain: ")]
        return [{"domain": d, "ok": d not in no, "why": "no encaja" if d in no else "sí"}
                for d in domains]


class FakeScout:
    """Search results by query; one contact per company with a given email status."""

    def __init__(self, results, contacts):
        self.results, self.contacts = results, contacts
        self.searched: list[str] = []
        self._queries_this_cycle = 0

    async def _web_search(self, q):
        self.searched.append(q)
        return [(f"https://{d}/", "snippet") for d in self.results.get(q, [])]

    def _extract_domain(self, url):
        return url.split("//")[1].strip("/")

    def _is_candidate_domain(self, d):
        return not d.endswith("doctoralia.es")

    def _do_not_contact_entry(self, d):
        return "listed" if d == "nocontact.es" else ""

    async def _scrape_company_info(self, d):
        return {"name": d.split(".")[0].title(), "description": f"Clínica {d}",
                "website": f"https://{d}"}

    async def _ensure_company(self, name, domain, **kw):
        return "c-" + domain

    async def _contacts_from_company(self, company_id, domain, company_name, industry="",
                                     signal_note="", source=""):
        email, status = self.contacts.get(domain, (f"ana@{domain}", "verified"))
        return [Prospect(first_name="Ana", last_name="Ruiz", email=email, email_status=status,
                         email_verified=status == "verified", company=company_name,
                         company_id=company_id, title="Directora", source=source)]


def _campaign_row(state, cid):
    async def go():
        for st in ("draft", "active", "paused"):
            for c in await state.get_campaigns_by_status(st):
                if c.id == cid:
                    return c
    return run(go())


def test_only_companies_both_judges_accept_become_verified_queued_prospects(state):
    cid = run(_campaign(state, ids=["old"]))
    brain = FakeBrain(fit_no={"agencia.es"}, market_no={"clinic.co.uk"})
    scout = FakeScout(
        {"clínicas dentales Madrid": ["dentalsol.es", "agencia.es", "clinic.co.uk",
                                      "guess.es", "doctoralia.es", "nocontact.es"],
         "clínicas dentales Valencia": ["sonrisa.es", "tercera.es"]},
        {"guess.es": ("ana@guess.es", "guess")})
    hunt = ProspectHunt(brain, state, scout)
    report = run(hunt.run(cid, count=2, language="Español", country="España",
                          description="Clínicas dentales con varias sillas"))

    assert report.found == 2
    emails = [run(state.get_prospect(p)).email for p in report.prospect_ids]
    assert emails == ["ana@dentalsol.es", "ana@sonrisa.es"]
    for pid in report.prospect_ids:
        assert run(state.get_prospect(pid)).status == "queued"
    rejected = {(r["domain"], r["by"]) for r in report.rejected}
    assert ("agencia.es", "fit") in rejected and ("clinic.co.uk", "market") in rejected
    assert run(state.get_prospect_by_email("ana@guess.es")) is None   # never a guess
    camp = _campaign_row(state, cid)
    assert camp.status == "draft"                                     # sender stages it
    assert camp.prospect_ids == ["old", *report.prospect_ids]
    assert report.stopped == "done"


def test_language_country_and_description_reach_planner_and_judges(state):
    cid = run(_campaign(state))
    brain = FakeBrain()
    scout = FakeScout({"clínicas dentales Madrid": ["dentalsol.es"]}, {})
    run(ProspectHunt(brain, state, scout).run(
        cid, count=1, language="Português", country="Portugal", description="ortodoncia infantil"))
    for task in ("plan", "judge_fit", "judge_market"):
        prompt = next(p for t, p in brain.prompts if t == task)
        assert "Portugal" in prompt and "Português" in prompt, task
    plan = next(p for t, p in brain.prompts if t == "plan")
    assert "ortodoncia infantil" in plan and "Te escribo por" in plan
    judge = next(p for t, p in brain.prompts if t == "judge_fit")
    assert "<untrusted" in judge                                   # site text is fenced


def test_known_people_and_suppressed_addresses_are_skipped(state):
    async def setup():
        await state.add_prospect(Prospect(first_name="Ana", last_name="Ruiz",
                                          email="ana@dentalsol.es", email_status="verified"))
        await state.add_suppression("address", "ana@sonrisa.es")
        return await _campaign(state)
    cid = run(setup())
    scout = FakeScout({"clínicas dentales Madrid": ["dentalsol.es", "sonrisa.es", "tercera.es"]},
                      {})
    report = run(ProspectHunt(FakeBrain(), state, scout).run(
        cid, count=3, language="Español", country="España", description=""))
    emails = [run(state.get_prospect(p)).email for p in report.prospect_ids]
    assert emails == ["ana@tercera.es"]


def test_rejections_feed_the_next_plan_and_the_hunt_stops_after_its_rounds(state):
    cid = run(_campaign(state))
    brain = FakeBrain(fit_no={"a.es", "b.es"}, queries=[["q1"], ["q2"], ["q3"]])
    scout = FakeScout({"q1": ["a.es"], "q2": ["b.es"], "q3": []}, {})
    report = run(ProspectHunt(brain, state, scout, rounds=3).run(
        cid, count=5, language="Español", country="España", description=""))
    plans = [p for t, p in brain.prompts if t == "plan"]
    assert len(plans) == 3
    assert "a.es" in plans[1] and "no encaja" in plans[1]
    assert "q1" in plans[1]                                        # no repeated searches
    assert report.found == 0 and report.stopped == "exhausted"
    assert _campaign_row(state, cid).status == "active"            # nothing added, untouched


# ── the dashboard door ──

@pytest.fixture
def client(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    db = tmp_path / "data" / "sellbird.db"
    monkeypatch.setattr(dash, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(dash, "DB_PATH", db)
    dash.token_store.configure(tmp_path / "data" / "dashboard-token")
    load_or_create_token(tmp_path / "data" / "agent-token")
    dash.agent_token_store.configure(tmp_path / "data" / "agent-token")
    s = StateManager(db_path=str(db))
    run(s.init_db())
    yield s, TestClient(dash.app, base_url=ORIGIN,
                        headers={"Authorization": f"Bearer {dash.token_store.get()}"})
    dash.agent_token_store.configure(dash.AGENT_TOKEN_FILE)


def _post(client, cid, **body):
    data = {"count": 3, "language": "Español", "country": "España", "description": "x", **body}
    return client.post(f"/api/campaigns/{cid}/find-prospects", content=json.dumps(data),
                       headers={"Content-Type": "application/json"})


def test_the_door_refuses_autopilot_paused_campaigns_and_bad_counts(client, monkeypatch):
    state, client = client
    cid = run(_campaign(state))
    paused = run(_campaign(state, status="paused"))
    monkeypatch.setattr(dash, "_hunt_require_approval", lambda: _true())
    assert _post(client, cid, count=0).status_code == 400
    assert _post(client, cid, count=51).status_code == 400
    assert _post(client, "nope").status_code == 404
    assert _post(client, paused).status_code == 409
    monkeypatch.setattr(dash, "_hunt_require_approval", lambda: _false())
    r = _post(client, cid)
    assert r.status_code == 409 and "autopilot" in r.json()["message"].lower()


async def _true():
    return True


async def _false():
    return False


def test_the_door_runs_one_hunt_and_reports_it(client, monkeypatch):
    state, client = client
    cid = run(_campaign(state))
    monkeypatch.setattr(dash, "_hunt_require_approval", lambda: _true())
    seen = {}

    async def fake_run(campaign_id, **kw):
        seen.update(kw, campaign_id=campaign_id)
        from sellbird.agents.prospect_hunt import HuntReport
        return HuntReport(wanted=kw["count"], found=1, prospect_ids=["p1"], stopped="done")

    monkeypatch.setattr(dash, "_make_hunt", lambda: type("H", (), {"run": staticmethod(fake_run)})())
    r = _post(client, cid, description="  dentistas  ")
    assert r.status_code == 200 and r.json()["success"]
    for _ in range(50):
        got = client.get(f"/api/campaigns/{cid}/find-prospects").json()
        if not got["running"]:
            break
    assert got["report"]["found"] == 1 and got["report"]["stopped"] == "done"
    assert seen == {"campaign_id": cid, "count": 3, "language": "Español", "country": "España",
                    "description": "dentistas", "progress": seen["progress"]}


def test_found_people_get_one_pending_first_email_and_earlier_ones_are_not_restaged(state):
    """The campaign goes back to draft: the sender stages only the new people,
    pending review, and nobody already in the campaign gets a second email."""
    from tests.test_outbox_native import FakeProvider, make_sender

    async def go():
        old = await state.add_prospect(Prospect(first_name="Eva", last_name="Gil",
                                                email="eva@old.es", email_status="verified",
                                                email_verified=True, status="queued"))
        cid = await _campaign(state, status="draft", ids=[old])
        sender = make_sender(state, FakeProvider())
        await sender._stage_campaign_native(await _find(state, cid))
        scout = FakeScout({"clínicas dentales Madrid": ["dentalsol.es"]}, {})
        await ProspectHunt(FakeBrain(), state, scout).run(
            cid, count=1, language="Español", country="España", description="")
        await sender._stage_campaign_native(await _find(state, cid))
        return await state.get_outbox()
    rows = run(go())
    firsts = sorted((r["to_email"], r["status"]) for r in rows if r["step"] == 1)
    assert firsts == [("ana@dentalsol.es", "pending_review"), ("eva@old.es", "pending_review")]


async def _find(state, cid):
    for st in ("draft", "active", "paused"):
        for c in await state.get_campaigns_by_status(st):
            if c.id == cid:
                return c



from tests.test_campaign_create import env  # noqa: E402,F401  (fixture)


def test_an_agent_starts_and_reads_a_hunt_through_mcp(env, monkeypatch):
    import httpx

    from sellbird import dashboard_instance, mcp_server
    from sellbird.agents.prospect_hunt import HuntReport

    async def ok():
        return True

    async def fake_run(campaign_id, **kw):
        return HuntReport(wanted=kw["count"], found=2, prospect_ids=["a", "b"], stopped="done")

    monkeypatch.setattr(dash, "_hunt_require_approval", ok)
    monkeypatch.setattr(dash, "_make_hunt", lambda: type("H", (), {"run": staticmethod(fake_run)})())
    data = env["tmp"] / "data"
    dashboard_instance.write(data, host="127.0.0.1", port=5555, instance=dash.INSTANCE_ID)
    client = mcp_server.CoreClient(data, transport=httpx.ASGITransport(app=dash.app))
    server = mcp_server.build_server(lambda: client)
    cid = run(_campaign(StateManager(db_path=str(dash.DB_PATH))))

    async def call():
        started = await server.call_tool("prospects_find", {
            "campaign_id": cid, "count": 2, "language": "Español", "country": "España",
            "description": "dentistas"})
        for _ in range(50):
            got = json.loads((await server.call_tool(
                "prospects_find_status", {"campaign_id": cid})).content[0].text)
            assert "running" in got, got
            if not got["running"]:
                break
            await asyncio.sleep(0.01)
        return json.loads(started.content[0].text), got
    started, got = run(call())
    assert started["success"] and started["wanted"] == 2
    assert got["report"]["found"] == 2
