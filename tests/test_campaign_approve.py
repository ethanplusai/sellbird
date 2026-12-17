"""Approving one campaign's first emails, a campaign with no follow-ups, and
first emails going out before follow-ups."""

import asyncio
import sqlite3

import pytest
from fastapi.testclient import TestClient

import sellbird.dashboard as dash
from sellbird.dashboard_auth import load_or_create_token
from sellbird.models.campaign import Campaign, EmailStep
from sellbird.state import HELD_FOR_REVIEW, StateManager

ORIGIN = "http://127.0.0.1:5555"
NOW = "2026-01-01T00:00:00"


def run(c):
    return asyncio.run(c)


async def _campaign(state, name="c", steps=3):
    return await state.add_campaign(Campaign(
        id="", name=name, channel="email", prospect_ids=[], status="active",
        sequence=[EmailStep(step=s, subject="s", body="b", delay_days=0)
                  for s in range(1, steps + 1)]))


async def _item(state, cid, pid, step=1, kind="sequence", status="pending_review",
                send_at=NOW, error=""):
    iid = await state.add_outbox_item(
        prospect_id=pid, campaign_id=cid, step=step, kind=kind,
        to_email=f"{pid}@example.com", subject="s", body="b",
        send_at=send_at, status=status)
    if error:
        await state.update_outbox_item(iid, error=error)
    return iid


@pytest.fixture
def state(tmp_path):
    s = StateManager(db_path=str(tmp_path / "sellbird.db"))
    run(s.init_db())
    return s


def _status(state, iid):
    with sqlite3.connect(state.db_path) as db:
        return db.execute("SELECT status, approved_by, error FROM outbox WHERE id = ?",
                          (iid,)).fetchone()


def test_approve_campaign_only_its_pending_first_emails(state):
    async def go():
        a, b = await _campaign(state, "a"), await _campaign(state, "b")
        ids = {
            "first": await _item(state, a, "p1"),
            "first_err": await _item(state, a, "p2", error="something old"),
            "step2": await _item(state, a, "p3", step=2),
            "step3": await _item(state, a, "p4", step=3),
            "reply": await _item(state, a, "p5", kind="reply"),
            "held": await _item(state, a, "p6", error=HELD_FOR_REVIEW + " link"),
            "other": await _item(state, b, "p7"),
        }
        assert await state.count_campaign_approvable(a) == 2
        n = await state.approve_campaign(a)
        return n, ids
    n, ids = run(go())
    assert n == 2
    assert _status(state, ids["first"]) == ("approved", "you", "")
    assert _status(state, ids["first_err"]) == ("approved", "you", "")
    for k in ("step2", "step3", "reply", "other"):
        assert _status(state, ids[k])[0] == "pending_review", k
    assert _status(state, ids["held"])[0] == "pending_review"
    assert _status(state, ids["held"])[2].startswith(HELD_FOR_REVIEW)


def test_no_follow_ups_cancels_pending_steps_and_hides_them_from_the_queue(state):
    async def go():
        a, b = await _campaign(state, "a"), await _campaign(state, "b")
        f = await _item(state, a, "p1", status="approved")
        s2 = await _item(state, a, "p2", step=2, status="approved")
        s3 = await _item(state, a, "p3", step=3)
        other = await _item(state, b, "p4", step=2)
        assert await state.count_campaign_pending_follow_ups(a) == 2
        cancelled = await state.set_campaign_no_follow_ups(a, True)
        # one that slips in later is never fetched for sending
        late = await _item(state, a, "p5", step=2, status="approved")
        due = await state.get_outbox(status="approved", due_before="2030-01-01",
                                     skip_paused_campaigns=True)
        return cancelled, f, s2, s3, other, late, due
    cancelled, f, s2, s3, other, late, due = run(go())
    assert cancelled == 2
    assert _status(state, s2)[0] == "cancelled"
    assert _status(state, s3)[0] == "cancelled"
    assert _status(state, f)[0] == "approved"
    assert _status(state, other)[0] == "pending_review"
    assert [i["id"] for i in due] == [f]
    assert late not in [i["id"] for i in due]


def test_no_follow_ups_off_cancels_nothing(state):
    async def go():
        a = await _campaign(state)
        await _item(state, a, "p1", step=2)
        return await state.set_campaign_no_follow_ups(a, False), await state.campaign_no_follow_ups(a)
    assert run(go()) == (0, False)


def test_queue_puts_first_emails_before_follow_ups_and_keeps_replies(state):
    async def go():
        a = await _campaign(state)
        fu = await _item(state, a, "p1", step=2, status="approved", send_at="2026-01-01T00:00:00")
        reply = await _item(state, "", "p2", kind="reply", status="approved",
                            send_at="2026-01-01T00:00:01")
        first = await _item(state, a, "p3", status="approved", send_at="2026-01-02T00:00:00")
        due = await state.get_outbox(status="approved", due_before="2030-01-01")
        return [i["id"] for i in due], fu, reply, first
    order, fu, reply, first = run(go())
    assert order == [reply, first, fu]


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


def test_api_approve_campaign_and_follow_ups(client):
    s, c = client
    async def setup():
        a = await _campaign(s)
        await _item(s, a, "p1")
        await _item(s, a, "p2", kind="reply")
        await _item(s, a, "p3", step=2)
        return a
    a = run(setup())
    camps = c.get("/api/campaigns").json()
    row = next(x for x in camps if x["id"] == a)
    assert row["approvable_first"] == 1 and row["pending_follow_ups"] == 1
    r = c.post(f"/api/campaigns/{a}/approve").json()
    assert r == {"success": True, "approved": 1}
    r = c.post(f"/api/campaigns/{a}/follow-ups", json={"on": False}).json()
    assert r["success"] and r["cancelled"] == 1 and r["no_follow_ups"] is True
    assert c.post("/api/campaigns/nope/approve").status_code == 404
