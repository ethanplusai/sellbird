"""Creating a draft campaign from the dashboard and the MCP server."""

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

import sellbird.dashboard as dash
from sellbird.dashboard_auth import load_or_create_token
from sellbird.state import Prospect, StateManager

ORIGIN = "http://127.0.0.1:5555"


@pytest.fixture
def env(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    db = tmp_path / "data" / "sellbird.db"
    monkeypatch.setattr(dash, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(dash, "DB_PATH", db)

    async def grade(email):
        return "verified"
    monkeypatch.setattr(dash, "_grade_address", grade)
    dash.token_store.configure(tmp_path / "data" / "dashboard-token")
    agent = load_or_create_token(tmp_path / "data" / "agent-token")
    dash.agent_token_store.configure(tmp_path / "data" / "agent-token")
    state = StateManager(db_path=str(db))

    async def seed():
        await state.init_db()
        ids = {}
        for email, status in (("ann@example.com", "new"), ("bob@example.com", "contacted"),
                              ("out@example.com", "opted_out"), ("dnc@example.com", "new")):
            ids[email] = await state.add_prospect(Prospect(
                first_name="A", last_name="B", title="", company="Example", email=email,
                email_status="verified", email_verified=True, status=status))
        await state.add_suppression("address", "dnc@example.com")
        return ids
    ids = asyncio.run(seed())
    yield {"state": state, "ids": ids, "tmp": tmp_path, "user": dash.token_store.get(),
           "agent": agent}
    dash.agent_token_store.configure(dash.AGENT_TOKEN_FILE)


def _client(token):
    return TestClient(dash.app, base_url=ORIGIN, headers={"Authorization": f"Bearer {token}"})


def _campaign(cid):
    import sqlite3
    with sqlite3.connect(dash.DB_PATH) as db:
        status, ids = db.execute("SELECT status, prospect_ids_json FROM campaigns WHERE id = ?",
                                 (cid,)).fetchone()
    return status, json.loads(ids)


BODY = {"name": "Spring", "subject": "A question for {{company}}", "body": "Hi {{first_name}}."}


def test_a_draft_from_people_already_here_leaves_out_the_never_email_ones(env):
    emails = ["ann@example.com", "bob@example.com", "out@example.com", "dnc@example.com",
              "nobody@example.com"]
    with _client(env["user"]) as c:
        r = c.post("/api/campaigns", json={**BODY, "prospect_emails": emails}).json()
    assert r["success"] and r["people"] == 2 and r["left_out"] == 2
    status, ids = _campaign(r["campaign_id"])
    assert status == "draft"
    assert set(ids) == {env["ids"]["ann@example.com"], env["ids"]["bob@example.com"]}
    # new becomes queued, so the writer doesn't draft a second campaign for them
    ann = asyncio.run(env["state"].get_prospect(env["ids"]["ann@example.com"]))
    assert ann.status == "queued"


def test_a_csv_is_imported_like_sellbird_import(env):
    csv = ("email,first_name,company\nnew@example.com,Nia,Example\n"
           "dnc@example.com,D,Example\nann@example.com,Ann,Example\n")
    with _client(env["user"]) as c:
        r = c.post("/api/campaigns", json={**BODY, "csv": csv}).json()
    assert r["success"] and r["people"] == 2  # new + ann; dnc never
    assert r["imported"]["added"] == 1 and r["imported"]["never_email"] == 1
    assert asyncio.run(env["state"].get_prospect_by_email("dnc@example.com")).status == "new"


def test_nothing_sendable_or_missing_fields_makes_no_campaign(env):
    with _client(env["user"]) as c:
        assert c.post("/api/campaigns", json={**BODY, "name": ""}).status_code == 400
        r = c.post("/api/campaigns", json={**BODY, "prospect_emails": ["dnc@example.com"]})
        assert r.status_code == 409
    import sqlite3
    with sqlite3.connect(dash.DB_PATH) as db:
        assert db.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0] == 0


def test_the_agent_may_create_a_draft_through_mcp(env):
    from sellbird import dashboard_instance, mcp_server
    data = env["tmp"] / "data"
    dashboard_instance.write(data, host="127.0.0.1", port=5555, instance=dash.INSTANCE_ID)
    client = mcp_server.CoreClient(data, transport=httpx.ASGITransport(app=dash.app))
    server = mcp_server.build_server(lambda: client)

    async def call():
        out = await server.call_tool("campaign_create", {
            **BODY, "prospect_emails": ["ann@example.com"]})
        return json.loads(out.content[0].text)
    r = asyncio.run(call())
    assert r["success"] and r["people"] == 1
    assert _campaign(r["campaign_id"])[0] == "draft"


def test_a_three_step_campaign_is_stored_in_order(env):
    steps = [{"subject": "Hi {{first_name}}", "body": "First.", "delay_days": 5},
             {"subject": "Re: {{company}}", "body": "Second.", "delay_days": 3},
             {"subject": "Last one", "body": "Third.", "delay_days": 4}]
    with _client(env["user"]) as c:
        r = c.post("/api/campaigns", json={"name": "Three", "steps": steps,
                                           "prospect_emails": ["ann@example.com"]}).json()
    assert r["success"]
    import sqlite3
    with sqlite3.connect(dash.DB_PATH) as db:
        seq = json.loads(db.execute("SELECT sequence_json FROM campaigns WHERE id = ?",
                                    (r["campaign_id"],)).fetchone()[0])
    assert [(s["step"], s["subject"], s["delay_days"]) for s in seq] == [
        (1, "Hi {{first_name}}", 0), (2, "Re: {{company}}", 3), (3, "Last one", 4)]


def test_a_merge_tag_sellbird_cant_fill_is_refused(env):
    steps = [{"subject": "Hi", "body": "Fine."},
             {"subject": "Hi", "body": "About {{city}}.", "delay_days": 2}]
    with _client(env["user"]) as c:
        r = c.post("/api/campaigns", json={"name": "Bad", "steps": steps,
                                           "prospect_emails": ["ann@example.com"]})
    assert r.status_code == 400 and "Email 2 has {{city}}" in r.json()["message"]


async def _sent_first_then_due_follow_up(tmp_path):
    from tests.test_outbox_native import FakeProvider, make_sender, seed_campaign, seed_prospect
    state = StateManager(db_path=str(tmp_path / "f.db"))
    await state.init_db()
    pid = await seed_prospect(state)
    campaign = await seed_campaign(state, [pid])
    provider = FakeProvider()
    sender = make_sender(state, provider, require_approval=False)
    await sender._stage_campaign_native(campaign)
    await sender._drain_due()
    assert len(provider.sent) == 1
    rows = await state.get_outbox()
    [first] = [r for r in rows if r["step"] == 1]
    [follow] = [r for r in rows if r["step"] == 2]
    # The first email went out long ago, so the follow-up is due by its spacing too.
    await state.update_outbox_item(first["id"], sent_at="2000-01-01T00:00:00")
    await state.update_outbox_item(follow["id"], send_at="2000-01-04T00:00:00")
    return state, sender, provider, pid, campaign, follow["id"]


@pytest.mark.asyncio
async def test_a_follow_up_is_not_sent_after_a_reply(tmp_path):
    state, sender, provider, pid, _, _ = await _sent_first_then_due_follow_up(tmp_path)
    await state.update_prospect_status(pid, "replied")
    await sender._drain_due()
    assert len(provider.sent) == 1


@pytest.mark.asyncio
async def test_without_a_reply_the_follow_up_goes(tmp_path):
    _, sender, provider, _, _, _ = await _sent_first_then_due_follow_up(tmp_path)
    await sender._drain_due()
    assert len(provider.sent) == 2


@pytest.mark.asyncio
async def test_a_paused_campaign_holds_its_follow_ups(tmp_path):
    state, sender, provider, _, campaign, fid = await _sent_first_then_due_follow_up(tmp_path)
    await state.update_campaign(campaign.id, status="paused")
    await sender._drain_due()
    assert len(provider.sent) == 1
    assert [r["status"] for r in await state.get_outbox() if r["id"] == fid] == ["approved"]
    await state.update_campaign(campaign.id, status="active")
    await sender._drain_due()
    assert len(provider.sent) == 2


def test_campaign_card_lists_its_recipients_and_each_opens_the_person():
    """Owner 2026-12-13: «Poder ver los emails de destino. Ahora no hay manera de verlos»."""
    from pathlib import Path
    js = (Path(__file__).resolve().parents[1] / "sellbird" / "web" / "app.js").read_text()
    assert "'<div class=\"sequence\">' + campaignRecipients(c)" in js
    fn = js[js.index("function campaignRecipients"):]
    fn = fn[:fn.index("\n}\n")]
    assert "r.email" in fn and "openPerson(" in fn and "Recipients (" in fn
