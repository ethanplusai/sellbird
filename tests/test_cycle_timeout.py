"""A slow agent hitting the cycle bound must not erase the outcomes of the
agents that already finished. Otherwise a long write_campaign makes a
handle_replies that read every reply look unread, and sending is held."""

import asyncio

import pytest

import sellbird.main as main


@pytest.mark.asyncio
async def test_finished_agents_keep_their_outcome_when_another_times_out(monkeypatch):
    monkeypatch.setattr(main, "CYCLE_TIMEOUT_SECONDS", 0.2)

    async def fast():
        return True

    async def slow():
        await asyncio.sleep(5)
        return True

    outcomes = await main._run_agents([("handle_replies", fast()), ("write_campaign", slow())])

    assert outcomes.get("handle_replies") is True
    assert "write_campaign" not in outcomes or outcomes["write_campaign"] is not True


@pytest.mark.asyncio
async def test_exceptions_are_still_outcomes(monkeypatch):
    async def boom():
        raise RuntimeError("nope")

    async def ok():
        return True

    outcomes = await main._run_agents([("a", boom()), ("b", ok())])
    assert isinstance(outcomes["a"], RuntimeError)
    assert outcomes["b"] is True


@pytest.mark.asyncio
async def test_slow_agent_is_cancelled(monkeypatch):
    monkeypatch.setattr(main, "CYCLE_TIMEOUT_SECONDS", 0.2)
    cancelled = asyncio.Event()

    async def slow():
        try:
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            cancelled.set()
            raise

    await main._run_agents([("x", slow())])
    assert cancelled.is_set()
