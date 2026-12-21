"""A reply is theirs even when it doesn't come from the exact address we wrote to.

Help desks answer from `info+noreply@`, and a colleague may answer in the same
thread. Dropping those replies with a log line loses the conversation: it was
marked read and never stored, so nobody saw it in Inbound.
"""

import pytest

from tests.test_outbox_native import (  # noqa: F401  (state is a fixture)
    FakeProvider, seed_prospect, state,
)


def _handler(state, monkeypatch):
    from sellbird.agents.handler import Handler
    from tests.test_outbox_native import Cfg, Env
    handler = Handler(brain=None, state=state, config=Cfg(), env=Env())
    handler.provider = FakeProvider()

    async def _gen(*a, **k):
        return "Thanks, happy to help."

    async def _intent(*a, **k):
        return "question"
    monkeypatch.setattr(handler, "_generate_response", _gen)
    monkeypatch.setattr(handler, "_classify_intent", _intent)
    return handler


@pytest.mark.asyncio
async def test_a_plus_tagged_sender_is_the_same_person(state, monkeypatch):
    pid = await seed_prospect(state, email="info@acme.example", status="contacted")
    await _handler(state, monkeypatch)._process_reply(
        "info+noreply@acme.example", "Here are some contacts.", "u1")
    assert (await state.get_prospect(pid)).status == "replied"


@pytest.mark.asyncio
async def test_a_colleague_answering_in_our_thread_reaches_the_person(state, monkeypatch):
    pid = await seed_prospect(state, email="ana@acme.example", status="contacted")
    await state.add_outbox_item(prospect_id=pid, to_email="ana@acme.example", subject="Hi",
                                body="Hello", send_at="2026-01-01T00:00:00", status="sent",
                                thread_ref="thread-1")
    await _handler(state, monkeypatch)._process_reply(
        "bea@acme.example", "Ana is out, I can help.", "u2", reply_meta={"thread_ref": "thread-1"})
    assert (await state.get_prospect(pid)).status == "replied"


@pytest.mark.asyncio
async def test_a_stranger_outside_our_threads_is_still_nobody(state, monkeypatch):
    pid = await seed_prospect(state, email="ana@acme.example", status="contacted")
    await _handler(state, monkeypatch)._process_reply(
        "bea@other.example", "Hi", "u3", reply_meta={"thread_ref": "unknown"})
    assert (await state.get_prospect(pid)).status == "contacted"


# ── Your own reply from Inbound: it goes in their thread and waits in the Outbox ──

async def _convo(state, pid):
    from sellbird.models.conversation import Conversation, Message
    return await state.add_conversation(Conversation(
        id="", prospect_id=pid, intent="question", stage="engaged", status="needs_human",
        thread=[Message(sender="prospect", content="Here are some contacts.")]))


@pytest.mark.asyncio
async def test_your_reply_waits_in_the_outbox_in_their_thread(state):
    from sellbird import leads
    pid = await seed_prospect(state, email="info@acme.example", status="replied")
    await state.add_outbox_item(prospect_id=pid, to_email="info@acme.example", subject="Quick idea",
                                body="Hello", send_at="2026-01-01T00:00:00", status="sent",
                                thread_ref="thread-9", mailbox_id="mb1")
    cid = await _convo(state, pid)
    got = await leads.queue_reply(state, None, cid, body="Could you send their addresses?")
    assert got["success"] and got["status"] == "pending_review"
    item = await state.get_outbox_item(got["outbox_id"])
    assert (item["kind"], item["to_email"], item["subject"], item["thread_ref"], item["mailbox_id"]) == \
        ("reply", "info@acme.example", "Re: Quick idea", "thread-9", "mb1")
    assert item["status"] == "pending_review" and item["conversation_id"] == cid


@pytest.mark.asyncio
async def test_an_empty_reply_or_an_unknown_conversation_is_refused(state):
    from sellbird import leads
    pid = await seed_prospect(state, email="info@acme.example", status="replied")
    cid = await _convo(state, pid)
    assert not (await leads.queue_reply(state, None, cid, body="  "))["success"]
    assert not (await leads.queue_reply(state, None, "nope", body="Hi"))["success"]


@pytest.mark.asyncio
async def test_no_reply_to_someone_who_must_never_be_emailed(state):
    from sellbird import leads
    pid = await seed_prospect(state, email="info@acme.example", status="replied")
    cid = await _convo(state, pid)
    await state.add_suppression("address", "info@acme.example", reason="opted out")
    assert await state.is_suppressed("info@acme.example")
    assert not (await leads.queue_reply(state, None, cid, body="Hi"))["success"]
