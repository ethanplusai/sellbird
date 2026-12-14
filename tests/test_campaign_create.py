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
