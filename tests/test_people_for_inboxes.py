"""Write to a named person, not info@: find the decision maker behind a role address.

A role address (info@, hola@, contacto@...) with no person's name is found whatever
its source; the finder reads the company's own site for people with the wanted
titles, resolves their address with the usual finder, and adds the deliverable ones.
"""
from types import SimpleNamespace

import pytest
import pytest_asyncio

from sellbird.agents.scout import Scout
from sellbird.models.prospect import COMPANY_INBOX_SOURCE, Prospect
from sellbird.people_for_inboxes import find_people_for_inboxes
from sellbird.state import StateManager


@pytest_asyncio.fixture
async def state(tmp_path):
    s = StateManager(str(tmp_path / "p.db"))
    await s.init_db()
    return s


# ── which addresses are role addresses ──

@pytest.mark.parametrize("email", ["info@example.com", "hola@example.es", "contacto@example.mx",
                                   "ventas@example.co", "pitch@example.vc", "oficina@example.com.py"])
def test_a_role_address_without_a_name_is_found_whatever_its_source(email):
    p = Prospect(email=email, company="Example", source="import")
    assert p.is_role_address


def test_a_person_or_a_named_role_address_is_not_one():
    assert not Prospect(email="ana.ruiz@example.com", source="import").is_role_address
    assert not Prospect(email="hola@example.com", first_name="Ana", source="import").is_role_address


def test_an_imported_role_address_keeps_its_greeting():
    # is_company_inbox drives "Hi there"; an imported hola@ must not start saying it.
    assert not Prospect(email="hola@example.es", source="import").is_company_inbox
    assert Prospect(email="info@example.com", source=COMPANY_INBOX_SOURCE).is_company_inbox


# ── the site pass honours the wanted titles and can skip the inbox fallback ──

def _scout(members, resolved=("", "guess")):
    config = SimpleNamespace(icp=SimpleNamespace(titles=["Owner"], industries=[], geography=[]),
                             channels=SimpleNamespace(linkedin=SimpleNamespace(enabled=False)))
    scout = Scout(brain=None, state=SimpleNamespace(), config=config, env=SimpleNamespace())

    async def team(domain):
        return members

    async def resolve(first, last, domain):
        return (f"{first}.{last}@{domain}".lower(), "verified") if resolved == "named" else resolved

    async def not_dup(p):
        return False

    async def inbox(*a, **k):
        raise AssertionError("the inbox fallback must not run")

    scout._scrape_team_page, scout._resolve_email = team, resolve
    scout._is_duplicate_prospect, scout._company_inbox_prospect = not_dup, inbox
    return scout


@pytest.mark.asyncio
async def test_the_site_pass_keeps_only_the_wanted_titles():
    members = [{"first_name": "Ana", "last_name": "Ruiz", "title": "Managing Partner"},
               {"first_name": "Leo", "last_name": "Paz", "title": "Analyst"}]
    found = await _scout(members, resolved="named")._contacts_from_company(
        "", "example.vc", "Example Ventures", "", titles=["Partner"], inbox_fallback=False)
    assert [(p.first_name, p.title, p.email, p.email_status) for p in found] == \
        [("Ana", "Managing Partner", "ana.ruiz@example.vc", "verified")]


# ── the finder ──

class FakeScout:
    def __init__(self, people_by_domain):
        self.people, self.calls, self.verify_emails = people_by_domain, [], True

    async def _contacts_from_company(self, company_id, domain, company_name, industry, **kw):
        self.calls.append((domain, kw))
        return [Prospect(company=company_name, **p) for p in self.people.get(domain, [])]


ANA = dict(first_name="Ana", last_name="Ruiz", title="Managing Partner",
           email="ana.ruiz@example.vc", email_status="verified")
GUESS = dict(first_name="Leo", last_name="Paz", title="Partner", email="leo.paz@example.vc", email_status="guess")


@pytest.mark.asyncio
async def test_preview_finds_the_person_and_adds_nobody(state):
    pid = await state.add_prospect(Prospect(email="pitch@example.vc", company="Example Ventures", source="import"))
    scout = FakeScout({"example.vc": [ANA, GUESS]})
    report = await find_people_for_inboxes(state, scout=scout, titles=["Partner"], dry_run=True)
    assert report["checked"] == 1 and report["added"] == 0
    row = report["companies"][0]
    assert row["domain"] == "example.vc" and row["inboxes"] == ["pitch@example.vc"]
    assert [(p["name"], p["email"], p["status"], p["added"]) for p in row["people"]] == [
        ("Ana Ruiz", "ana.ruiz@example.vc", "verified", False),
        ("Leo Paz", "leo.paz@example.vc", "guess", False)]
    assert scout.calls == [("example.vc", {"titles": ["Partner"], "inbox_fallback": False,
                                          "source": "team_page_for_inbox", "enough": 1})]
    assert await state.get_prospect_by_email("ana.ruiz@example.vc") is None
    assert (await state.get_prospect(pid)).email == "pitch@example.vc"


@pytest.mark.asyncio
async def test_adding_keeps_only_deliverable_people_and_one_lookup_per_company(state):
    for e in ("info@example.vc", "pitch@example.vc"):
        await state.add_prospect(Prospect(email=e, company="Example Ventures", industry="VC", source="import"))
    scout = FakeScout({"example.vc": [ANA, GUESS]})
    report = await find_people_for_inboxes(state, scout=scout, titles=["Partner"], dry_run=False)
    assert len(scout.calls) == 1 and report["added"] == 1
    ana = await state.get_prospect_by_email("ana.ruiz@example.vc")
    assert ana and ana.first_name == "Ana" and ana.status == "new" and ana.industry == "VC"
    assert await state.get_prospect_by_email("leo.paz@example.vc") is None      # a guess is never added


@pytest.mark.asyncio
async def test_people_and_free_mail_are_never_looked_up(state):
    await state.add_prospect(Prospect(email="ana@example.com", first_name="Ana", last_name="Ruiz",
                                      title="CEO", company="Example", source="import"))
    await state.add_prospect(Prospect(email="info@gmail.com", company="Someone", source="import"))
    scout = FakeScout({})
    report = await find_people_for_inboxes(state, scout=scout, dry_run=True)
    assert scout.calls == [] and report["checked"] == 0


@pytest.mark.asyncio
async def test_only_the_given_prospects_are_looked_at(state):
    a = await state.add_prospect(Prospect(email="info@example.vc", company="A", source="import"))
    await state.add_prospect(Prospect(email="info@example.org", company="B", source="import"))
    scout = FakeScout({})
    await find_people_for_inboxes(state, scout=scout, prospect_ids=[a], dry_run=True)
    assert [c[0] for c in scout.calls] == ["example.vc"]


# ── the dashboard route ──

from tests.test_campaign_approve import client, run  # noqa: E402,F401  (client is a fixture)


def test_the_route_reads_a_campaigns_people_and_previews_by_default(client, monkeypatch):
    import sqlite3
    import sellbird.config as cfg
    import sellbird.people_for_inboxes as pfi
    state, http = client
    seen = {}

    async def fake(st, config, env, **kw):
        seen.update(kw)
        return {"checked": 1, "added": 0, "companies": []}

    monkeypatch.setattr(pfi, "find_people_for_inboxes", fake)
    monkeypatch.setattr(cfg, "load_config", lambda *a, **k: None)
    monkeypatch.setattr(cfg, "load_env", lambda *a, **k: None)
    db = sqlite3.connect(state.db_path)
    db.execute("INSERT INTO campaigns (id, name, channel, prospect_ids_json, status, created_at) "
               "VALUES ('c1', 'Investors', 'email', '[\"p1\", \"p2\"]', 'active', '2026-01-01')")
    db.commit()
    got = http.post("/api/people/for-inboxes", json={"campaign_id": "c1", "titles": ["Partner", " "]}).json()
    assert got == {"success": True, "dry_run": True, "checked": 1, "added": 0, "companies": []}
    assert seen == {"prospect_ids": ["p1", "p2"], "titles": ["Partner"], "dry_run": True, "per_company": 1, "max_credits": None, "max_added": None}
    assert http.post("/api/people/for-inboxes", json={"campaign_id": "nope"}).status_code == 404
    http.post("/api/people/for-inboxes", json={"dry_run": False})
    assert seen["dry_run"] is False and seen["prospect_ids"] is None
    http.post("/api/people/for-inboxes", json={"per_company": 9})
    assert seen["per_company"] == 3


# ── the writer skips the inbox once a named colleague can be written to ──

@pytest.mark.asyncio
async def test_an_inbox_waits_while_a_named_colleague_can_be_written_to(state):
    inbox = await state.add_prospect(Prospect(email="hola@example.es", company="Ejemplo", source="import",
                                              email_status="verified"))
    assert await state.named_colleague_to_write(inbox) is False
    await state.add_prospect(Prospect(email="ana.ruiz@example.es", first_name="Ana", last_name="Ruiz",
                                      title="CEO", company="Ejemplo", email_status="guess"))
    assert await state.named_colleague_to_write(inbox) is False          # a guess is never written to
    await state.add_prospect(Prospect(email="leo.paz@example.es", first_name="Leo", last_name="Paz",
                                      title="Socio", company="Ejemplo", email_status="verified"))
    assert await state.named_colleague_to_write(inbox) is True


def test_the_writer_holds_such_an_inbox_and_asks_an_inbox_to_pass_it_on():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "sellbird" / "agents" / "writer.py").read_text(encoding="utf-8")
    assert "p.is_role_address and await self.state.named_colleague_to_write(p.id)" in src
    assert "ask them to pass it to the person who" in src


# ── credits: verify only while the company still has nobody reachable ──

@pytest.mark.asyncio
async def test_one_reachable_person_per_company_stops_the_lookups():
    members = [{"first_name": "Ana", "last_name": "Ruiz", "title": "Managing Partner"},
               {"first_name": "Leo", "last_name": "Paz", "title": "General Partner"}]
    scout = _scout(members, resolved="named")
    asked = []
    resolve = scout._resolve_email

    async def counting(first, last, domain):
        asked.append(first)
        return await resolve(first, last, domain)

    scout._resolve_email = counting
    found = await scout._contacts_from_company(
        "", "example.vc", "Example Ventures", "", titles=["Partner"], inbox_fallback=False, enough=1)
    assert asked == ["Ana"] and [p.first_name for p in found] == ["Ana"]


@pytest.mark.asyncio
async def test_an_unreachable_first_person_lets_the_next_one_be_tried():
    members = [{"first_name": "Ana", "last_name": "Ruiz", "title": "Managing Partner"},
               {"first_name": "Leo", "last_name": "Paz", "title": "General Partner"}]
    scout = _scout(members)
    statuses = iter([("ana.ruiz@example.vc", "invalid"), ("leo.paz@example.vc", "verified")])

    async def resolve(first, last, domain):
        return next(statuses)

    scout._resolve_email = resolve
    found = await scout._contacts_from_company(
        "", "example.vc", "Example Ventures", "", titles=["Partner"], inbox_fallback=False, enough=1)
    assert [(p.first_name, p.email_status) for p in found] == [("Ana", "invalid"), ("Leo", "verified")]


@pytest.mark.asyncio
async def test_the_finder_asks_for_one_reachable_person_per_company(state):
    await state.add_prospect(Prospect(email="info@example.vc", company="Example Ventures"))
    scout = FakeScout({})
    await find_people_for_inboxes(state, scout=scout, titles=["Partner"])
    assert scout.calls[0][1]["enough"] == 1


@pytest.mark.asyncio
async def test_the_preview_spends_no_credit_and_adding_verifies(state):
    await state.add_prospect(Prospect(email="info@example.vc", company="Example Ventures"))
    seen = []

    class Recording(FakeScout):
        async def _contacts_from_company(self, *a, **kw):
            seen.append(self.verify_emails)
            return []

    scout = Recording({})
    await find_people_for_inboxes(state, scout=scout, titles=["Partner"])
    await find_people_for_inboxes(state, scout=scout, titles=["Partner"], dry_run=False)
    assert seen == [False, True]


@pytest.mark.asyncio
async def test_a_scout_that_does_not_verify_asks_for_no_verification(monkeypatch):
    import sellbird.agents.scout as scout_mod
    asked = {}

    async def fake_find(first, last, domain, verify=True, **kw):
        asked["verify"] = verify
        return SimpleNamespace(email="ana.ruiz@example.vc", status="guess")

    monkeypatch.setattr(scout_mod, "find_email", fake_find)
    scout = Scout(brain=None, state=SimpleNamespace(), config=SimpleNamespace(), env=SimpleNamespace())
    scout.verify_emails = False
    assert await scout._resolve_email("Ana", "Ruiz", "example.vc") == ("ana.ruiz@example.vc", "guess")
    assert asked["verify"] is False


@pytest.mark.asyncio
async def test_two_people_per_company_can_be_asked_for(state):
    await state.add_prospect(Prospect(email="info@example.vc", company="Example Ventures"))
    scout = FakeScout({})
    await find_people_for_inboxes(state, scout=scout, titles=["Partner"], per_company=2)
    assert scout.calls[0][1]["enough"] == 2


def test_the_cli_takes_people_per_company(monkeypatch, tmp_path):
    import sys
    import sellbird.cli as cli
    import sellbird.people_for_inboxes as pfi
    import sellbird.state as state_mod
    got = {}

    async def fake(state, config=None, env=None, **kw):
        got.update(kw)
        return {"checked": 0, "added": 0, "companies": []}

    monkeypatch.setattr(pfi, "find_people_for_inboxes", fake)
    real = state_mod.StateManager
    monkeypatch.setattr(state_mod, "StateManager", lambda *a, **k: real(str(tmp_path / "c.db")))
    monkeypatch.setattr(sys, "argv", ["sellbird", "people-for-inboxes", "--per-company", "2"])
    cli.main()
    assert got["per_company"] == 2 and got["dry_run"] is True


@pytest.mark.asyncio
async def test_someone_already_on_file_is_never_looked_up_again():
    """A rerun spent a credit on each person it had already added before noticing the duplicate."""
    members = [{"first_name": "Ana", "last_name": "Ruiz", "title": "Managing Partner"},
               {"first_name": "Leo", "last_name": "Paz", "title": "General Partner"}]
    scout = _scout(members, resolved="named")
    asked = []
    resolve = scout._resolve_email

    async def counting(first, last, domain):
        asked.append(first)
        return await resolve(first, last, domain)

    async def ana_on_file(p):
        return p.first_name == "Ana"

    scout._resolve_email, scout._is_duplicate_prospect = counting, ana_on_file
    found = await scout._contacts_from_company(
        "", "example.vc", "Example Ventures", "", titles=["Partner"], inbox_fallback=False, enough=1)
    assert asked == [] and found == []


@pytest.mark.asyncio
async def test_a_credit_limit_stops_between_companies_and_reports_the_spend(state, monkeypatch):
    import sellbird.integrations.email_finder as ef_mod
    for i in range(3):
        await state.add_prospect(Prospect(email=f"info@example{i}.vc", company=f"Example {i}"))

    class Spending(FakeScout):
        async def _contacts_from_company(self, *a, **kw):
            ef_mod.paid_checks += 2          # two verifier calls per company
            return []

    monkeypatch.setattr(ef_mod, "paid_checks", 0)
    report = await find_people_for_inboxes(state, scout=Spending({}), titles=["Partner"],
                                           dry_run=False, max_credits=3)
    assert report["checked"] == 2 and report["credits_used"] == 4 and report["stopped"] == "credit_limit"


def test_each_verifier_call_is_counted(monkeypatch):
    import asyncio
    import sellbird.integrations.email_finder as ef_mod

    class Client:
        def __init__(self, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def get(self, *a, **k): return SimpleNamespace(status_code=500, json=lambda: {})

    monkeypatch.setattr(ef_mod.httpx, "AsyncClient", Client)
    monkeypatch.setattr(ef_mod, "paid_checks", 0)
    asyncio.run(ef_mod.verify_reoon("a@example.com", "k"))
    asyncio.run(ef_mod.verify_zerobounce("a@example.com", "k"))
    assert ef_mod.paid_checks == 2


@pytest.mark.asyncio
async def test_a_lead_target_stops_once_enough_people_were_added(state):
    for i in range(3):
        await state.add_prospect(Prospect(email=f"info@example{i}.vc", company=f"Example {i}"))
    people = {f"example{i}.vc": [dict(ANA, email=f"ana.ruiz@example{i}.vc")] for i in range(3)}
    report = await find_people_for_inboxes(state, scout=FakeScout(people), titles=["Partner"],
                                           dry_run=False, max_added=2)
    assert report["added"] == 2 and report["checked"] == 2 and report["stopped"] == "target_reached"


# ── Claude's web search names the people a site doesn't ──

WEB_ANSWER = ('Found them: [{"first_name": "Ana", "last_name": "Ruiz", "title": "Managing Partner",'
              ' "source_url": "https://news.example/fund"},'
              ' {"first_name": "Guess", "last_name": "Who", "title": "Partner",'
              ' "source_url": "https://www.google.com/search?q=x"},'
              ' {"first_name": "", "last_name": "Paz", "title": "Partner", "source_url": "https://a.example"}]')


def _web_scout(monkeypatch, members, answer=WEB_ANSWER):
    import sellbird.agents.scout as scout_mod
    from sellbird import claude_runtime
    scout = _scout(members, resolved="named")
    scout.brain = SimpleNamespace(provider="claude", transport=None)
    scout.config.icp.titles = ["Partner"]
    calls = []

    async def call(prompt, timeout=240.0):
        calls.append(prompt)
        return {"is_error": False, "result": answer}
    monkeypatch.setattr(claude_runtime, "web_search_call", call)
    monkeypatch.setattr(claude_runtime, "find_claude", lambda env=None: "/bin/claude")
    monkeypatch.setattr(scout_mod, "_web_people_used", {})
    return scout, calls


@pytest.mark.asyncio
async def test_a_site_that_names_nobody_gets_its_people_from_the_web_with_their_page(monkeypatch):
    scout, calls = _web_scout(monkeypatch, members=[])
    found = await scout._contacts_from_company(
        "", "example.vc", "Example Ventures", "", titles=["Partner"], inbox_fallback=False)
    assert [(p.first_name, p.last_name, p.email, p.email_status, p.source_url) for p in found] == \
        [("Ana", "Ruiz", "ana.ruiz@example.vc", "verified", "https://news.example/fund")]
    assert len(calls) == 1 and "example.vc" in calls[0] and "Never guess a name" in calls[0]


@pytest.mark.asyncio
async def test_a_site_that_names_its_people_never_asks_the_web(monkeypatch):
    members = [{"first_name": "Leo", "last_name": "Paz", "title": "Partner"}]
    scout, calls = _web_scout(monkeypatch, members)
    found = await scout._contacts_from_company(
        "", "example.vc", "Example Ventures", "", titles=["Partner"], inbox_fallback=False)
    assert [p.first_name for p in found] == ["Leo"] and calls == []


@pytest.mark.asyncio
async def test_web_lookups_stop_at_the_daily_cap_and_without_a_claude_brain(monkeypatch):
    import sellbird.agents.scout as scout_mod
    scout, calls = _web_scout(monkeypatch, members=[])
    monkeypatch.setattr(scout_mod, "WEB_PEOPLE_PER_DAY", 1)
    for _ in range(2):
        await scout._contacts_from_company("", "example.vc", "Example Ventures", "",
                                           titles=["Partner"], inbox_fallback=False)
    assert len(calls) == 1
    scout.brain = SimpleNamespace(provider="codex", transport=None)
    monkeypatch.setattr(scout_mod, "_web_people_used", {})
    assert scout._web_people_available() is False
