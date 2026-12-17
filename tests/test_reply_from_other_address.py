"""A reply in the thread from an address Sellbird never wrote to.

An assistant, a colleague or the same person from another address answers the
email. Matched by sender alone it was dropped ("No prospect found"): their
follow-ups kept going and an opt-out was ignored. Now the thread finds the
person Sellbird wrote to.
"""
import pytest

from sellbird.integrations.mail_provider import InboundMessage
from tests.test_outbox_native import (  # noqa: F401  (state is a fixture)
    FakeProvider, _now_iso, make_handler, seed_prospect, state,
)


async def _sent_and_queued(state):
    pid = await seed_prospect(state, email="jane@acme.example", status="contacted")
    sent = await state.add_outbox_item(
        prospect_id=pid, to_email="jane@acme.example", subject="hi", body="b",
        send_at=_now_iso(), status="approved", campaign_id="c1", step=1)
    await state.update_outbox_item(sent, status="sent", message_id="<out1@sales.example>",
                                   thread_ref="<out1@sales.example>", sent_at=_now_iso())
    await state.add_outbox_item(
        prospect_id=pid, to_email="jane@acme.example", subject="follow", body="b",
        send_at=_now_iso(), status="approved", campaign_id="c1", step=2)
    return pid


def _reply(body, frm="assistant@acme.example", **kw):
    return InboundMessage(provider_id="in-" + frm, from_email=frm, subject="Re: hi",
                          body=body, message_id="<r1@acme.example>", **kw)


@pytest.mark.asyncio
async def test_a_colleagues_reply_stops_the_sequence_and_goes_to_you(state):
    pid = await _sent_and_queued(state)
    provider = FakeProvider()
    provider.inbound = [_reply("Jane is away, I handle these. What does it cost?",
                               in_reply_to="<out1@sales.example>")]
    handler = make_handler(state, provider, intent="question")
    await handler._run_native()

    assert len(await state.get_outbox(status="cancelled")) == 1
    assert (await state.get_prospect(pid)).status == "replied"
    [convo] = await state.get_conversations_by_status("needs_human")
    assert convo.prospect_id == pid
    assert "assistant@acme.example" in convo.thread[-1].content
    # Nothing drafted to an address Sellbird never wrote to.
    assert await state.get_outbox(status="pending_review") == []


@pytest.mark.asyncio
async def test_a_colleagues_opt_out_is_honoured_for_both_addresses(state):
    pid = await _sent_and_queued(state)
    provider = FakeProvider()
    provider.inbound = [_reply("Please stop emailing us.",
                               in_reply_to="<out1@sales.example>")]
    await make_handler(state, provider)._run_native()

    assert (await state.get_prospect(pid)).status == "opted_out"
    assert await state.is_suppressed("jane@acme.example")
    assert await state.is_suppressed("assistant@acme.example")


@pytest.mark.asyncio
async def test_the_provider_thread_finds_it_without_in_reply_to(state):
    pid = await _sent_and_queued(state)
    provider = FakeProvider()
    provider.inbound = [_reply("Not now, thanks.", thread_ref="<out1@sales.example>")]
    await make_handler(state, provider, intent="not_interested")._run_native()
    assert len(await state.get_outbox(status="cancelled")) == 1
    assert (await state.get_prospect(pid)).status != "contacted"


@pytest.mark.asyncio
async def test_a_stranger_outside_any_thread_is_still_ignored(state):
    pid = await _sent_and_queued(state)
    provider = FakeProvider()
    provider.inbound = [_reply("Unrelated newsletter", frm="news@other.example",
                               in_reply_to="<nothing@other.example>")]
    await make_handler(state, provider)._run_native()
    assert await state.get_outbox(status="cancelled") == []
    assert (await state.get_prospect(pid)).status == "contacted"
