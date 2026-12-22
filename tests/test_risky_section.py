"""Risky addresses (owner 2026-12-21): «Deberíamos tener un apartado con Arriesgados con
los mails arriesgados y un botón Aprobar tb para los mismos». With send_to_risky off a
risky person never gets a draft; the Risky section lists them and Approve lets one go."""
import asyncio

import pytest

from sellbird.state import Campaign, EmailStep
from tests.test_campaign_approve import client, run  # noqa: F401  (client is a fixture)
from tests.test_outbox_native import (  # noqa: F401  (state is a fixture)
    FakeProvider, make_sender, seed_prospect, state,
)


async def _active(state, pids, name="Inversores"):
    cid = await state.add_campaign(Campaign(
        id="", name=name, channel="email", prospect_ids=pids, status="active",
        sequence=[EmailStep(step=s, subject="hi {{first_name}}", body="Body for {{company}}. Question?",
                            delay_days=0) for s in (1, 2)]))
    return cid


def _seed(state):
    async def go():
        risky = await seed_prospect(state, email="ana@acme.example", estatus="risky")
        sure = await seed_prospect(state, email="bob@acme.example", estatus="verified")
        cid = await _active(state, [risky, sure])
        return risky, sure, cid
    return run(go())


def test_the_outbox_lists_risky_people_who_got_no_email(client):
    state, http = client
    risky, _, cid = _seed(state)
    got = http.get("/api/outbox").json()
    assert [(r["prospect_id"], r["email"], r["campaign_name"]) for r in got["risky"]] == [
        (risky, "ana@acme.example", "Inversores")]
    assert got["risky_total"] == 1


def test_approve_takes_one_off_the_list_and_approve_all_takes_the_rest(client):
    state, http = client
    risky, _, cid = _seed(state)
    other = run(seed_prospect(state, email="cy@else.example", estatus="risky"))
    db = __import__("sqlite3").connect(state.db_path)
    db.execute("UPDATE campaigns SET prospect_ids_json = ? WHERE id = ?", (f'["{risky}", "{other}"]', cid))
    db.commit()
    assert http.post(f"/api/risky/{risky}/approve").json() == {"success": True, "approved": 1}
    assert [r["prospect_id"] for r in http.get("/api/outbox").json()["risky"]] == [other]
    assert http.post("/api/risky/approve-all").json() == {"success": True, "approved": 1}
    assert http.get("/api/outbox").json()["risky"] == []


@pytest.mark.asyncio
async def test_an_approved_risky_person_gets_a_first_email_already_approved(state):
    risky = await seed_prospect(state, email="ana@acme.example", estatus="risky")
    held = await seed_prospect(state, email="cy@else.example", estatus="risky")
    await _active(state, [risky, held])
    await state.accept_risky(risky)
    sender = make_sender(state, FakeProvider())
    for campaign in await state.campaigns_with_accepted_risky():
        await sender._stage_campaign_native(campaign)
    rows = {(r["to_email"], r["step"]): (r["status"], r["approved_by"]) for r in await state.get_outbox()}
    assert rows == {("ana@acme.example", 1): ("approved", "you"),
                    ("ana@acme.example", 2): ("pending_review", "")}
    assert await state.campaigns_with_accepted_risky() == []


@pytest.mark.asyncio
async def test_an_approved_risky_email_goes_out_with_risky_sending_off(state):
    risky = await seed_prospect(state, email="ana@acme.example", estatus="risky")
    await _active(state, [risky])
    await state.accept_risky(risky)
    provider = FakeProvider()
    sender = make_sender(state, provider)
    for campaign in await state.campaigns_with_accepted_risky():
        await sender._stage_campaign_native(campaign)
    await sender._drain_due()
    assert [m["to"] for m in provider.sent] == ["ana@acme.example"]


@pytest.mark.asyncio
async def test_a_risky_email_nobody_approved_still_never_goes_out(state):
    risky = await seed_prospect(state, email="ana@acme.example", estatus="risky")
    await state.add_outbox_item(prospect_id=risky, to_email="ana@acme.example", subject="s",
                                body="Body. Question?", send_at="2026-01-01T00:00:00",
                                status="approved", campaign_id="c1", step=1)
    provider = FakeProvider()
    await make_sender(state, provider)._drain_due()
    assert provider.sent == []


def test_the_panel_has_a_risky_section_with_approve_buttons():
    from pathlib import Path
    js = (Path(__file__).parent.parent / "sellbird/web/app.js").read_text()
    assert "table('Risky', data.risky," in js and "riskyApprove(" in js and "riskyApproveAll()" in js


def test_back_to_risky_drops_unsent_emails_and_lists_them_again(client):
    """Owner 2026-12-22: five of the first eight risky emails bounced. «Vuelve a poner
    los arriesgados en arriesgados»: unsent mail is dropped, sent mail stays."""
    state, http = client
    risky, _, cid = _seed(state)
    gone = run(seed_prospect(state, email="dee@gone.example", estatus="risky"))
    db = __import__("sqlite3").connect(state.db_path)
    db.execute("UPDATE campaigns SET prospect_ids_json = ? WHERE id = ?", (f'["{risky}", "{gone}"]', cid))
    db.commit()
    assert http.post("/api/risky/approve-all").json()["approved"] == 2

    async def stage():
        sender = make_sender(state, FakeProvider())
        for campaign in await state.campaigns_with_accepted_risky():
            await sender._stage_campaign_native(campaign)
    run(stage())
    sent = db.execute("SELECT id FROM outbox WHERE to_email = 'dee@gone.example' AND step = 1").fetchone()[0]
    db.execute("UPDATE outbox SET status = 'sent' WHERE id = ?", (sent,))
    db.commit()
    assert http.get("/api/outbox").json()["risky_queued"] == 3

    assert http.post("/api/risky/unapprove").json() == {"success": True, "dropped": 3}
    got = http.get("/api/outbox").json()
    assert [r["prospect_id"] for r in got["risky"]] == [risky] and got["risky_queued"] == 0
    assert [r[0] for r in db.execute("SELECT status FROM outbox")] == ["sent"]
    assert not run(state.risky_accepted(risky))
