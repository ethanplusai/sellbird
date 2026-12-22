"""Drafts are written even while sending is paused, and a campaign switched on
before it was ever staged still gets its emails (owner 2026-12-22: «Waiting 40»
and nothing to approve)."""
import pytest

from sellbird.agents.sender import KILL_SWITCH_KEY
from sellbird.state import StateManager
from tests.test_outbox_native import FakeProvider, make_sender, seed_campaign, seed_prospect


async def _setup(tmp_path):
    state = StateManager(db_path=str(tmp_path / "s.db"))
    await state.init_db()
    pid = await seed_prospect(state)
    campaign = await seed_campaign(state, [pid])
    provider = FakeProvider()
    return state, campaign, provider, make_sender(state, provider)


@pytest.mark.asyncio
async def test_paused_sending_still_writes_the_drafts_and_sends_nothing(tmp_path):
    state, campaign, provider, sender = await _setup(tmp_path)
    await state.set_setting(KILL_SWITCH_KEY, "paused from dashboard")
    await sender._run_native()
    rows = await state.get_outbox()
    assert sorted((r["step"], r["status"]) for r in rows) == [(1, "pending_review"), (2, "pending_review")]
    assert provider.sent == []


@pytest.mark.asyncio
async def test_an_active_campaign_never_staged_gets_its_drafts_once(tmp_path):
    state, campaign, provider, sender = await _setup(tmp_path)
    await state.update_campaign(campaign.id, status="active")     # switched on before staging
    await sender._run_native()
    assert len(await state.get_outbox()) == 2
    for row in await state.get_outbox():
        await state.reject_outbox_item(row["id"])                   # the owner drops them
    await sender._run_native()
    assert sorted(r["status"] for r in await state.get_outbox()) == ["rejected", "rejected"]
