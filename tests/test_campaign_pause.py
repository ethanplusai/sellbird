"""Pausing and resuming one campaign (on Instantly or sent by Sellbird itself)
from the dashboard and the MCP server, and the sender honoring it."""

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

import sellbird.dashboard as dash
from sellbird.dashboard_auth import load_or_create_token
from sellbird.models.campaign import Campaign, EmailStep
from sellbird.state import StateManager

ORIGIN = "http://127.0.0.1:5555"


class FakeInstantly:
    def __init__(self, ok=True):
        self.ok, self.calls = ok, []

    async def pause_campaign(self, cid):
        self.calls.append(("pause", cid))
        return {"id": cid} if self.ok else None

    async def activate_campaign(self, cid):
        self.calls.append(("activate", cid))
        return {"id": cid} if self.ok else None


@pytest.fixture
def env(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    db = tmp_path / "data" / "sellbird.db"
    monkeypatch.setattr(dash, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(dash, "DB_PATH", db)
    dash.token_store.configure(tmp_path / "data" / "dashboard-token")
    agent = load_or_create_token(tmp_path / "data" / "agent-token")
    dash.agent_token_store.configure(tmp_path / "data" / "agent-token")
    fake = FakeInstantly()
    monkeypatch.setattr(dash, "_instantly_client", lambda: fake)
    state = StateManager(db_path=str(db))

    def add(status, remote):
        async def go():
            await state.init_db()
            return await state.add_campaign(Campaign(
                id="", name="c", channel="email", prospect_ids=[], status=status,
                instantly_campaign_id=remote,
                sequence=[EmailStep(step=1, subject="s", body="b", delay_days=0)]))
        return asyncio.run(go())

    cid = add("active", "inst-1")
    local = add("draft", "")
    yield {"state": state, "cid": cid, "local": local, "fake": fake, "tmp": tmp_path,
           "user": dash.token_store.get(), "agent": agent}
    dash.agent_token_store.configure(dash.AGENT_TOKEN_FILE)


def _client(token):
    return TestClient(dash.app, base_url=ORIGIN, headers={"Authorization": f"Bearer {token}"})


def _status(env, cid):
    import sqlite3
    with sqlite3.connect(dash.DB_PATH) as db:
        return db.execute("SELECT status FROM campaigns WHERE id = ?", (cid,)).fetchone()[0]


def test_the_user_pauses_and_resumes_a_campaign(env):
    with _client(env["user"]) as c:
        r = c.post(f"/api/campaigns/{env['cid']}/pause")
        assert r.status_code == 200 and r.json() == {"success": True, "status": "paused"}
        assert _status(env, env["cid"]) == "paused"
        r = c.post(f"/api/campaigns/{env['cid']}/resume")
        assert r.json() == {"success": True, "status": "active"}
    assert _status(env, env["cid"]) == "active"
    assert env["fake"].calls == [("pause", "inst-1"), ("activate", "inst-1")]


def test_an_instantly_failure_changes_nothing_and_says_why(env):
    env["fake"].ok = False
    with _client(env["user"]) as c:
        r = c.post(f"/api/campaigns/{env['cid']}/pause")
    assert r.status_code == 502 and not r.json()["success"]
    assert "Instantly didn't pause the campaign" in r.json()["message"]
    assert _status(env, env["cid"]) == "active"


def test_an_unknown_campaign_is_refused(env):
    with _client(env["user"]) as c:
        assert c.post("/api/campaigns/nope/pause").status_code == 404
    assert env["fake"].calls == []


def test_a_native_campaign_pauses_and_resumes_in_sellbird(env):
    asyncio.run(env["state"].update_campaign(env["local"], status="active"))
    with _client(env["user"]) as c:
        r = c.post(f"/api/campaigns/{env['local']}/pause")
        assert r.json() == {"success": True, "status": "paused"}
        assert _status(env, env["local"]) == "paused"
        assert c.post(f"/api/campaigns/{env['local']}/pause").json()["success"]  # repeat is fine
        r = c.post(f"/api/campaigns/{env['local']}/resume")
        assert r.json() == {"success": True, "status": "active"}
    assert _status(env, env["local"]) == "active"
    assert env["fake"].calls == []  # Instantly never touched


def test_a_native_campaign_that_is_not_running_is_refused(env):
    with _client(env["user"]) as c:  # env["local"] is a draft
        r = c.post(f"/api/campaigns/{env['local']}/pause")
        assert r.status_code == 409 and "This one is draft" in r.json()["message"]
    assert _status(env, env["local"]) == "draft"


def test_the_agent_pauses_a_native_campaign_but_never_resumes_it(env):
    asyncio.run(env["state"].update_campaign(env["local"], status="active"))
    with _client(env["agent"]) as c:
        assert c.post(f"/api/campaigns/{env['local']}/pause").json()["success"]
        assert c.post(f"/api/campaigns/{env['local']}/resume").status_code == 403
    assert _status(env, env["local"]) == "paused"


def test_the_agent_can_pause_but_never_resume(env):
    with _client(env["agent"]) as c:
        assert c.post(f"/api/campaigns/{env['cid']}/pause").json()["success"]
        assert c.post(f"/api/campaigns/{env['cid']}/resume").status_code == 403
    assert _status(env, env["cid"]) == "paused"
    assert env["fake"].calls == [("pause", "inst-1")]


def test_the_mcp_tools_pause_and_cannot_resume(env):
    from sellbird import dashboard_instance, mcp_server

    data = env["tmp"] / "data"
    dashboard_instance.write(data, host="127.0.0.1", port=5555, instance=dash.INSTANCE_ID)
    client = mcp_server.CoreClient(data, transport=httpx.ASGITransport(app=dash.app))
    server = mcp_server.build_server(lambda: client)

    async def call(name, args):
        return json.loads((await server.call_tool(name, args)).content[0].text)

    paused = asyncio.run(call("campaign_pause", {"campaign_id": env["cid"]}))
    assert paused["paused"] is True and paused["status"] == "paused"
    resumed = asyncio.run(call("campaign_resume", {"campaign_id": env["cid"]}))
    assert resumed["ok"] is False and resumed["status"] == 403
    assert _status(env, env["cid"]) == "paused"


# ── the native sender honors a paused campaign ──

@pytest.mark.asyncio
async def test_the_sender_holds_a_paused_campaigns_email_until_resumed(tmp_path):
    from tests.test_outbox_native import FakeProvider, make_sender, seed_campaign, seed_prospect
    state = StateManager(db_path=str(tmp_path / "s.db"))
    await state.init_db()
    pid = await seed_prospect(state)
    campaign = await seed_campaign(state, [pid])
    provider = FakeProvider()
    sender = make_sender(state, provider, require_approval=False)
    await sender._stage_campaign_native(campaign)
    await state.update_campaign(campaign.id, status="paused")
    await sender._drain_due()
    assert provider.sent == []
    rows = [r for r in await state.get_outbox() if r["step"] == 1]
    assert [r["status"] for r in rows] == ["approved"]  # still queued, not dropped
    await state.update_campaign(campaign.id, status="active")
    await sender._drain_due()
    assert [m["to"] for m in provider.sent] == ["jane@acme.com"]


@pytest.mark.asyncio
async def test_the_writer_drafts_nothing_for_a_paused_campaign(tmp_path):
    from tests.test_writer_feedback import RecordingBrain, prospect, writer
    state = StateManager(db_path=str(tmp_path / "s.db"))
    await state.init_db()
    cid = await state.add_campaign(Campaign(
        id="", name="c", channel="email", prospect_ids=[], status="paused",
        sequence=[EmailStep(step=1, subject="s", body="b", delay_days=0)]))
    pid = await prospect(state, "Ana")
    w = writer(RecordingBrain({"subject": "hi", "body": "Hi Ana, who answers the phones?"}),
               state, "gmail")
    await w._personalize_first_emails(cid, [await state.get_prospect(pid)])
    assert await state.get_outbox() == []
