"""A reply that raises while being handled is retried, then handed to you:
never dropped, never stored twice, and never left holding sending for good."""

import asyncio

import pytest

from sellbird.integrations.mail_provider import InboundMessage
from tests.test_outbox_native import (  # noqa: F401
    FakeProvider, _now_iso, make_handler, seed_prospect, state,
)


async def _follow_up(state):
    """Someone already emailed, with an approved follow-up waiting."""
    pid = await seed_prospect(state, email="b@two.example", status="contacted")
    for step, status in ((1, "sent"), (2, "approved")):
        item = await state.add_outbox_item(
            prospect_id=pid, to_email="b@two.example", subject=f"s{step}",
            body="Would Thursday at 2pm work for a call?", send_at=_now_iso(),
            status=status, campaign_id="c1", step=step)
        if status == "sent":
            await state.update_outbox_item(item, message_id="<sent@example.org>")
    return pid


def _handler(state, body="How much is it?", **msg):
    provider = FakeProvider()
    provider.inbound = [InboundMessage(**{
        "provider_id": "in1", "from_email": "b@two.example", "subject": "Re: s1",
        "body": body, **msg})]
    return make_handler(state, provider)


async def _broken(*_a, **_k):
    raise RuntimeError("database is locked")


async def _approved(state):
    return await state.get_outbox(status="approved")


async def _conversations(state):
    return [c for s in ("open", "needs_human") for c in await state.get_conversations_by_status(s)]


@pytest.mark.asyncio
async def test_an_opt_out_that_hits_an_error_is_honoured_on_the_next_cycle(state):
    pid = await _follow_up(state)
    handler = _handler(state, "unsubscribe")
    works, handler._process_reply = handler._process_reply, _broken
    assert await handler.run() is False  # sending is held
    assert "couldn't be handled" in handler.last_read_problem
    assert not await state.is_reply_processed("in1")

    handler._process_reply = works
    assert await handler.run() is True
    assert (await state.get_prospect(pid)).status == "opted_out"
    assert await _approved(state) == []
    assert await state.is_reply_processed("in1")
    assert not await state.get_setting("reply_failures:in1")


@pytest.mark.asyncio
@pytest.mark.parametrize("broken", ["_process_reply", "_our_text"])
async def test_a_reply_that_keeps_failing_goes_to_you_and_frees_sending(state, broken):
    await _follow_up(state)
    handler = _handler(state)
    setattr(handler, broken, _broken)
    assert [await handler.run() for _ in range(4)] == [False, False, True, True]
    assert await _approved(state) == []
    [convo] = await _conversations(state)
    assert convo.status == "needs_human"
    assert [m.content for m in convo.thread] == ["How much is it?"]


@pytest.mark.asyncio
@pytest.mark.parametrize("failures, status", [(1, "open"), (3, "needs_human")])
async def test_a_failure_after_storing_does_not_store_it_twice(state, failures, status):
    await _follow_up(state)
    # They repeat our line without quoting it: it isn't part of their message.
    handler = _handler(state, "How much is it?\nWould Thursday at 2pm work for a call?")
    works, handler._queue_native_reply = handler._queue_native_reply, _broken
    for _ in range(failures):
        await handler.run()
    handler._queue_native_reply = works
    assert await handler.run() is True
    [convo] = await _conversations(state)
    assert convo.status == status
    assert [m.content for m in convo.thread] == ["How much is it?"]


@pytest.mark.asyncio
async def test_the_same_words_in_a_new_reply_are_kept(state):
    await _follow_up(state)
    handler = _handler(state, "Any news?")
    await handler.run()
    handler.provider.inbound[0].provider_id = "in2"
    await handler.run()
    [convo] = await _conversations(state)
    assert [m.content for m in convo.thread if m.sender == "prospect"] == ["Any news?"] * 2


@pytest.mark.asyncio
async def test_a_bounce_that_keeps_failing_still_stops_its_follow_ups(state):
    pid = await _follow_up(state)
    handler = _handler(state, "no such user", from_email="mailer-daemon@example.org",
                       in_reply_to="<sent@example.org>", is_bounce=True)
    handler._handle_bounce = _broken
    assert [await handler.run() for _ in range(3)] == [False, False, True]
    assert await _approved(state) == []
    assert (await state.get_prospect(pid)).email_status == "invalid"


@pytest.mark.asyncio
async def test_a_cycle_cancelled_part_way_leaves_the_reply_to_be_read_again(state):
    await _follow_up(state)
    handler = _handler(state)

    async def cancelled(*_a, **_k):
        raise asyncio.CancelledError

    handler._process_reply = cancelled
    with pytest.raises(asyncio.CancelledError):
        await handler.run()
    assert not await state.is_reply_processed("in1")


@pytest.mark.asyncio
async def test_an_error_after_queueing_the_answer_does_not_queue_two(state):
    await _follow_up(state)
    handler = _handler(state)
    works = handler._queue_native_reply

    async def queue_then_fail(*a, **k):
        await works(*a, **k)
        await _broken()

    handler._queue_native_reply = queue_then_fail
    await handler.run()
    handler._queue_native_reply = works
    assert await handler.run() is True
    assert len(await state.get_outbox(status="pending_review")) == 1
