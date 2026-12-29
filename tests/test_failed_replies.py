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
    for key in ("reply_tries:in1", "reply_stored:in1"):
        assert not await state.get_setting(key)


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


def _fails(works, *, times=1, after=False, error=RuntimeError("database is locked"),
           when=lambda *a: True):
    """``works``, except that its first ``times`` calls (matching ``when``) raise."""
    left = [times]

    async def call(*a, **k):
        fail = left[0] and when(*a)
        if fail:
            left[0] -= 1
            if after:
                await works(*a, **k)
            raise error
        return await works(*a, **k)

    return call


async def _until_handled(handler):
    for _ in range(6):
        try:
            if await handler.run():
                return
        except (asyncio.CancelledError, asyncio.TimeoutError):
            pass
    raise AssertionError("never handled")


@pytest.mark.asyncio
async def test_a_reply_that_always_times_out_does_not_block_the_ones_behind_it(state):
    await _follow_up(state)
    other = await seed_prospect(state, email="z@three.example", status="contacted")
    handler = _handler(state)
    handler.provider.inbound.append(InboundMessage(
        provider_id="in2", from_email="z@three.example", subject="s", body="unsubscribe"))

    async def cut_off(*_a, **_k):
        raise asyncio.CancelledError  # what the cycle's time limit does

    handler._classify_intent = cut_off
    await _until_handled(handler)
    assert (await state.get_prospect(other)).status == "opted_out"
    [convo] = await _conversations(state)
    assert convo.status == "needs_human"


@pytest.mark.asyncio
async def test_a_model_that_is_down_does_not_use_up_the_tries(state):
    from sellbird.brain import BrainUnavailable
    await _follow_up(state)
    handler = _handler(state)
    works = handler._classify_intent

    async def down(*_a, **_k):
        raise BrainUnavailable("usage limit")

    handler._classify_intent = down
    for _ in range(5):
        assert await handler.run() is False
    handler._classify_intent = works
    assert await handler.run() is True
    [convo] = await _conversations(state)
    assert convo.status == "open"


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [RuntimeError("locked"), asyncio.CancelledError()])
async def test_a_retry_keeps_one_message_one_stage_step_and_one_event(state, error):
    await _follow_up(state)
    handler = _handler(state)
    handler.provider.inbound.append(InboundMessage(
        provider_id="in2", from_email="b@two.example", subject="s", body="And the setup?"))
    handler._queue_native_reply = _fails(handler._queue_native_reply, error=error)
    stages, events = [], []
    real_stage, real_event = handler._determine_stage, state.record_event

    def stage(intent, current, text):
        stages.append(text)
        return real_stage(intent, current, text)

    async def event(kind, data):
        events.append(data["text"])
        return await real_event(kind, data)

    handler._determine_stage, state.record_event = stage, event
    await _until_handled(handler)
    [convo] = await _conversations(state)
    once_each = ["And the setup?", "How much is it?"]
    assert sorted(m.content for m in convo.thread) == sorted(stages) == sorted(events) == once_each


@pytest.mark.asyncio
@pytest.mark.parametrize("body, intent, status", [
    ("Not for us", "not_interested", "lost"), ("unsubscribe", "question", "opted_out")])
async def test_a_retry_after_the_conversation_closed_reuses_it(state, body, intent, status):
    pid = await _follow_up(state)
    handler = _handler(state, body)
    handler.brain._intent = intent
    state.update_prospect_status = _fails(
        state.update_prospect_status, after=True, when=lambda _pid, s: s == status)
    await _until_handled(handler)
    assert (await state.get_prospect(pid)).status == status
    [convo] = await state.get_conversations_by_status("closed")
    assert [m.content for m in convo.thread] == [body]
    assert await _conversations(state) == []


@pytest.mark.asyncio
async def test_giving_up_stops_the_follow_ups_to_colleagues_too(state):
    await _follow_up(state)  # at Acme
    colleague = await seed_prospect(state, email="c@two.example", status="contacted")
    await state.add_outbox_item(
        prospect_id=colleague, to_email="c@two.example", subject="s", body="b",
        send_at=_now_iso(), status="approved", campaign_id="c1", step=2)
    handler = _handler(state)
    handler._process_reply = _broken
    await _until_handled(handler)
    assert await _approved(state) == []


@pytest.mark.asyncio
async def test_a_bounce_tried_again_counts_once(state):
    await _follow_up(state)
    handler = _handler(state, "no such user", from_email="mailer-daemon@example.org",
                       in_reply_to="<sent@example.org>", is_bounce=True)
    state.log_action = _fails(state.log_action)
    await _until_handled(handler)
    assert await state.get_setting("bounce_count") == "1"


def _events(state):
    seen, works = [], state.record_event

    async def record(kind, data):
        seen.append((kind, data["intent"], data["needs_you"]))
        return await works(kind, data)

    state.record_event = record
    return seen


@pytest.mark.asyncio
@pytest.mark.parametrize("broken", ["_our_text", "_classify_intent", "_process_reply"])
@pytest.mark.parametrize("body, opted_out", [
    ("unsubscribe", True),
    # Our own footer, quoted without a mark, is not their opt-out.
    ('Yes, call me on Tuesday please.\n\nNot interested? Reply "no thanks" and I won\'t email again.', False),
])
async def test_giving_up_still_honours_an_opt_out(state, broken, body, opted_out):
    pid = await _follow_up(state)
    handler = _handler(state, body)
    setattr(handler, broken, _broken)
    await _until_handled(handler)
    assert ((await state.get_prospect(pid)).status == "opted_out") is opted_out
    assert bool(await state.is_suppressed("b@two.example")) is opted_out


@pytest.mark.asyncio
async def test_giving_up_honours_an_opt_out_only_the_model_recognised(state):
    pid = await _follow_up(state)
    handler = _handler(state, "Leave me be, would you")
    handler.brain._intent = "unsubscribe"
    # Fails on each of the three tries, then works for the hand-over.
    state.update_prospect_status = _fails(
        state.update_prospect_status, times=3, when=lambda _pid, status: status == "opted_out")
    await _until_handled(handler)
    assert (await state.get_prospect(pid)).status == "opted_out"
    assert await state.is_suppressed("b@two.example")


@pytest.mark.asyncio
async def test_giving_up_keeps_the_inbox_and_tells_listeners_once(state):
    await _follow_up(state)
    handler = _handler(state)
    handler._process_reply = _broken
    events = _events(state)
    for _ in range(3):
        await handler._read_inbox(handler.provider, "box2")
    [convo] = await _conversations(state)
    async with state._connect() as db:
        async with db.execute("SELECT mailbox_id FROM conversations WHERE id = ?", (convo.id,)) as rows:
            assert (await rows.fetchone())[0] == "box2"
    assert events == [("reply.received", "escalate", True)]


@pytest.mark.asyncio
async def test_an_error_between_storing_and_the_event_does_not_lose_the_event(state):
    await _follow_up(state)
    handler = _handler(state)
    events = _events(state)
    state.update_conversation = _fails(state.update_conversation)  # tagging the inbox
    assert [await handler._read_inbox(handler.provider, "box2") for _ in range(2)] == [False, True]
    assert events == [("reply.received", "question", False)]
    assert not await state.get_setting("reply_told:in1")


@pytest.mark.asyncio
@pytest.mark.parametrize("times", [1, 3])
async def test_a_meeting_they_booked_is_recorded_once(state, times):
    pid = await _follow_up(state)
    handler = _handler(state, "I just booked a time on your calendar. How much is it?")
    handler._queue_native_reply = _fails(handler._queue_native_reply, times=times)
    await _until_handled(handler)
    assert len(await state.get_meetings()) == 1
    assert (await state.get_prospect(pid)).status == "meeting"


@pytest.mark.asyncio
async def test_an_accepted_offer_is_handed_off_once(state, monkeypatch):
    from sellbird import handoff
    calls = []

    async def hand_off(*_a):
        calls.append(1)
        return {"ok": True, "text": "done"}

    async def draft(*_a, **_k):
        return "On its way."

    monkeypatch.setattr(handoff, "hand_off", hand_off)
    await _follow_up(state)
    handler = _handler(state, "Yes please, send it over")
    handler.brain._intent = "accepted_offer"
    handler._generate_response = draft
    handler._queue_native_reply = _fails(handler._queue_native_reply)
    await _until_handled(handler)
    assert len(calls) == 1
    assert len(await state.get_outbox(status="pending_review")) == 1
