"""A hung agent must not erase the outcomes of agents that finished."""
import asyncio

import sellbird.main as main


def test_hung_agent_keeps_finished_outcomes(monkeypatch):
    monkeypatch.setattr(main, "CYCLE_TIMEOUT_SECONDS", 0.2)

    async def reads_replies():
        return True

    async def fails():
        raise ValueError("boom")

    async def hangs():
        await asyncio.sleep(60)

    outcomes = asyncio.run(main._run_agents([
        ("handle_replies", reads_replies()),
        ("prospect", fails()),
        ("profile", hangs()),
    ]))

    assert outcomes["handle_replies"] is True
    assert isinstance(outcomes["prospect"], ValueError)
    assert "profile" not in outcomes
