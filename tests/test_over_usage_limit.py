"""Over the usage limit, approved email still goes out: replies are read
first with no model call, and whoever replied (and colleagues) is stopped."""

import pytest

from sellbird.main import send_without_model
from tests.test_company_stop import _person, _queued, _status
from tests.test_outbox_native import (  # noqa: F401  (fixture)
    FakeProvider, InboundMessage, make_handler, make_sender, state,
)


def _agents(state, replies=()):
    provider = FakeProvider()
    provider.inbound = [InboundMessage(provider_id=f"in-{who}", from_email=who, subject="Re: hi", body=body)
                        for who, body in replies]
    provider.confirmed = []
    provider.confirm_read = lambda: provider.confirmed.append(True)
    handler = make_handler(state, provider)
    calls = []
    real = handler.brain.think

    async def think(*a, **k):
        calls.append(a)
        return await real(*a, **k)
    handler.brain.think = think
    return provider, handler, make_sender(state, provider), calls


@pytest.mark.asyncio
async def test_sends_what_is_approved_and_stops_whoever_replied(state):  # noqa: F811
    people = ["jo@acme.example", "al@acme.example", "ok@other.example", "no@third.example"]
    ids = {e: await _queued(state, await _person(state, e, status="new"), e, step=1) for e in people}
    pending = await _queued(state, await _person(state, "w@wait.example"), "w@wait.example",
                            status="pending_review", step=1)
    provider, handler, sender, calls = _agents(state, [
        ("jo@acme.example", "Who are you exactly?"),        # needs the model: deferred
        ("no@third.example", "Please remove me from your list."),
    ])
    await send_without_model(handler, sender, state)

    assert [m["to"] for m in provider.sent] == ["ok@other.example"]
    assert calls == []
    for who in ("jo@acme.example", "al@acme.example", "no@third.example"):
        assert (await _status(state, ids[who]))[0] == "cancelled"
    assert (await _status(state, pending))[0] == "pending_review"
    # The opt-out was handled; the question is kept for the next normal cycle.
    assert await state.is_reply_processed("in-no@third.example")
    assert not await state.is_reply_processed("in-jo@acme.example")
    assert provider.confirmed == []

    assert await handler.run() is True                      # the limit has reset
    assert calls and await state.is_reply_processed("in-jo@acme.example")
    assert provider.confirmed == [True]


@pytest.mark.asyncio
async def test_sends_nothing_when_the_inbox_cant_be_read(state):  # noqa: F811
    item = await _queued(state, await _person(state, "ok@other.example"), "ok@other.example", step=1)
    provider, handler, sender, _ = _agents(state)

    async def down(limit=50):
        raise RuntimeError("inbox down")
    provider.get_replies = down
    await send_without_model(handler, sender, state)
    assert provider.sent == []
    assert (await _status(state, item))[0] == "approved"


@pytest.mark.asyncio
async def test_the_heartbeat_over_the_limit_reads_then_sends_and_nothing_else(state, monkeypatch):  # noqa: F811
    import asyncio

    from sellbird.config import SellbirdConfig
    from tests import test_send_window as tw
    calls, stop = [], asyncio.Event()
    cfg = SellbirdConfig(**tw.BASE, channels={"email": {"provider": "gmail"}})
    main_mod = tw._patch_heartbeat(monkeypatch, cfg, state, calls, stop)
    monkeypatch.setattr(main_mod, "in_quiet_hours", lambda c: False)

    class Over(tw._Brain):
        async def is_within_budget(self, *a, **k):
            return False
    monkeypatch.setattr(main_mod, "Brain", Over)

    from sellbird.agents import handler as handler_mod

    async def without_model(self):
        calls.append("replies_no_model")
        return True
    monkeypatch.setattr(handler_mod.Handler, "run_without_model", without_model, raising=False)
    await asyncio.wait_for(main_mod.heartbeat(stop), timeout=30)
    assert calls == ["replies_no_model", "send"]
