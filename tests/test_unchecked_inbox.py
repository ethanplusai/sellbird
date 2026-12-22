"""send_to_unchecked_inbox: email a company's published inbox no verifier checked.

For running without verifier credits. Only an address the company prints on
its own site (source company_inbox) qualifies; a pattern-guessed address is
never sent, whatever the setting says.
"""

from types import SimpleNamespace

import pytest

from sellbird.gate import email_sendable, pre_send_check, unchecked_inbox_of
from sellbird.models.prospect import COMPANY_INBOX_SOURCE
from sellbird.state import Prospect
from tests.test_outbox_native import (  # noqa: F401  (fixture)
    Cfg, FakeProvider, make_sender, seed_campaign, state,
)

BODY = "Hi there. A short note about Acme. Would that help?\n\n1 Example Street"


def _p(status="guess", source=COMPANY_INBOX_SOURCE, email="info@acme.example"):
    return Prospect(first_name="", last_name="", title="General inbox", company="Acme",
                    email=email, email_status=status, source=source)


@pytest.mark.parametrize("status,source,allow_risky,unchecked,ok", [
    ("verified", "known_company_backfill", False, False, True),
    ("risky", "known_company_backfill", False, False, False),
    ("risky", "known_company_backfill", True, False, True),
    ("guess", COMPANY_INBOX_SOURCE, False, False, False),
    ("guess", COMPANY_INBOX_SOURCE, False, True, True),
    ("guess", "known_company_backfill", True, True, False),   # a pattern guess
    ("invalid", COMPANY_INBOX_SOURCE, True, True, False),
])
def test_what_may_be_emailed(status, source, allow_risky, unchecked, ok):
    assert email_sendable(_p(status, source), allow_risky, unchecked) is ok


def test_the_setting_defaults_off():
    assert unchecked_inbox_of(SimpleNamespace()) is False
    assert unchecked_inbox_of(SimpleNamespace(channels=SimpleNamespace(
        email=SimpleNamespace(send_to_unchecked_inbox=True)))) is True


def test_the_gate_lets_an_unchecked_inbox_through_only_when_on():
    p = _p()
    off = pre_send_check(p.email, "hello", BODY, prospect=p)
    on = pre_send_check(p.email, "hello", BODY, prospect=p, unchecked_inbox=True)
    assert any("not deliverable" in r for r in off.reasons)
    assert not any("not deliverable" in r for r in on.reasons)


def test_the_gate_never_lets_a_pattern_guess_through():
    p = _p(source="known_company_backfill", email="jane@acme.example")
    gate = pre_send_check(p.email, "hello", BODY, prospect=p, unchecked_inbox=True)
    assert any("not deliverable" in r for r in gate.reasons)


@pytest.mark.asyncio
async def test_writable_counts_include_unchecked_inboxes_only_when_on(state):
    await state.add_prospect(_p())
    await state.add_prospect(_p(source="known_company_backfill", email="jane@acme.example"))

    assert await state.count_writable_prospects() == 0
    assert await state.count_writable_prospects(unchecked_inbox=True) == 1
    assert await state.count_recent_unusable_prospects() == 2
    assert await state.count_recent_unusable_prospects(unchecked_inbox=True) == 1
    summary = await state.get_state_summary(unchecked_inbox=True)
    assert summary["writable_prospects"] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("on,staged", [(False, 0), (True, 2)])
async def test_the_sender_stages_an_unchecked_inbox_only_when_on(state, monkeypatch, on, staged):
    monkeypatch.setattr(Cfg.channels.email, "send_to_unchecked_inbox", on, raising=False)
    inbox = await state.add_prospect(_p())
    guess = await state.add_prospect(_p(source="known_company_backfill",
                                        email="jane@acme.example"))
    await seed_campaign(state, [inbox, guess])

    await make_sender(state, FakeProvider())._run_native()

    queued = await state.get_outbox(status="pending_review")
    assert len(queued) == staged                       # both steps, inbox only
    assert all(q["to_email"] == "info@acme.example" for q in queued)
