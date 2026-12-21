"""Outbound lists every sent email, a page at a time ("Show more"), and
Inbound's Reply queues your own answer through the dashboard."""

from tests.test_campaign_approve import client, run  # noqa: F401  (client is a fixture)
from tests.test_outbox_native import seed_prospect


def _sent(state, n):
    async def go():
        pid = await seed_prospect(state, email="ana@acme.example", status="contacted")
        for i in range(n):
            await state.add_outbox_item(prospect_id=pid, to_email="ana@acme.example", subject=f"s{i}",
                                        body="Hello", send_at="2026-01-01T00:00:00", status="sent")
        return pid
    pid = run(go())
    db = __import__("sqlite3").connect(state.db_path)
    for rid, subject in db.execute("SELECT id, subject FROM outbox").fetchall():
        db.execute("UPDATE outbox SET sent_at = ? WHERE id = ?", (f"2026-01-01T00:{int(subject[1:]):02d}:00", rid))
    db.commit()
    return pid


def test_the_outbox_says_how_many_were_sent_in_all(client):
    state, http = client
    _sent(state, 30)
    got = http.get("/api/outbox").json()
    assert len(got["sent"]) == 25 and got["sent_total"] == 30


def test_show_more_pages_through_every_sent_email_newest_first(client):
    state, http = client
    _sent(state, 30)
    first = http.get("/api/outbox/sent?offset=0&limit=25").json()
    more = http.get("/api/outbox/sent?offset=25&limit=25").json()
    assert first["total"] == 30 and len(first["sent"]) == 25 and len(more["sent"]) == 5
    subjects = [r["subject"] for r in first["sent"] + more["sent"]]
    assert subjects == [f"s{i}" for i in range(29, -1, -1)]
    assert "body" not in first["sent"][0]


def test_reply_route_queues_your_answer_for_approval(client):
    from sellbird.models.conversation import Conversation, Message
    state, http = client
    pid = _sent(state, 1)
    cid = run(state.add_conversation(Conversation(
        id="", prospect_id=pid, intent="question", stage="engaged", status="needs_human",
        thread=[Message(sender="prospect", content="Hi")])))
    got = http.post(f"/api/conversations/{cid}/reply", json={"body": "Thanks!"}).json()
    assert got["success"] and got["status"] == "pending_review"
    assert http.post(f"/api/conversations/{cid}/reply", json={"body": ""}).status_code == 409


def test_the_outbox_counts_every_approved_email_not_just_the_listed_ones(client):
    """71 were approved, the list holds 50, and the panel said «Approved and scheduled 50»."""
    state, http = client

    async def go():
        pid = await seed_prospect(state, email="ana@acme.example", status="contacted")
        for i in range(71):
            await state.add_outbox_item(prospect_id=pid, to_email="ana@acme.example", subject=f"s{i}",
                                        body="Hello", send_at="2026-01-01T00:00:00", status="approved")
    run(go())
    got = http.get("/api/outbox").json()
    assert len(got["approved"]) == 50 and got["approved_total"] == 71


def test_the_panel_shows_the_approved_total():
    from pathlib import Path
    js = (Path(__file__).parent.parent / "sellbird/web/app.js").read_text()
    assert "jump('Approved and scheduled', data.approved_total ?? (data.approved || []).length" in js
    assert "title === 'Approved and scheduled' ? Math.max(rows.length, Number(data.approved_total) || 0)" in js
