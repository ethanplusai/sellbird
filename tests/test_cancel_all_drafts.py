"""Owner 2026-12-21: «Los Drafs tb deben tener con Cancel All y la opción tb de
cancelar uno por uno». Cancel all drops every draft waiting for review and
nothing else: approved, sending and sent email stay as they are."""

import sqlite3

from tests.test_campaign_approve import client, run  # noqa: F401  (client is a fixture)
from tests.test_outbox_native import seed_prospect


def _seed(state):
    async def go():
        pid = await seed_prospect(state, email="ana@acme.example", status="new")
        for i, status in enumerate(["pending_review", "pending_review", "approved", "sending", "sent"]):
            await state.add_outbox_item(prospect_id=pid, to_email="ana@acme.example", subject=f"s{i}",
                                        body="Hello", send_at="2026-01-01T00:00:00", status=status)
    run(go())


def _statuses(state):
    db = sqlite3.connect(state.db_path)
    return sorted(r[0] for r in db.execute("SELECT status FROM outbox"))


def test_cancel_all_rejects_only_the_drafts_waiting_for_review(client):
    state, http = client
    _seed(state)
    got = http.post("/api/outbox/reject-all").json()
    assert got == {"success": True, "cancelled": 2}
    assert _statuses(state) == ["approved", "rejected", "rejected", "sending", "sent"]


def test_cancel_all_is_logged_as_yours(client):
    state, http = client
    _seed(state)
    http.post("/api/outbox/reject-all")
    db = sqlite3.connect(state.db_path)
    row = db.execute("SELECT action_type, agent FROM actions WHERE action_type = 'outbox_cancel_all'").fetchone()
    assert row == ("outbox_cancel_all", "user")


def test_cancelling_one_still_works(client):
    state, http = client
    _seed(state)
    rid = sqlite3.connect(state.db_path).execute("SELECT id FROM outbox WHERE subject = 's0'").fetchone()[0]
    assert http.post(f"/api/outbox/{rid}/reject").json() == {"success": True}
    assert _statuses(state).count("rejected") == 1
