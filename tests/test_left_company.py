"""A reply saying "I no longer work there" never stops the company."""
from sellbird.agents.handler import LEFT_COMPANY_RE


def test_left_company_phrases_match():
    for text in (
        "No, thank you. I am no longer with Example Labs.",
        "I'm no longer at Acme, please reach out to someone else.",
        "I left the company in October.",
        "Not with Example Co anymore.",
        "I don't work at Example anymore, sorry.",
        "Friday was my last day at Example.",
        "I've moved on from Example.",
    ):
        assert LEFT_COMPANY_RE.search(text), text


def test_ordinary_replies_dont_match():
    for text in (
        "No thanks.",
        "I left you a voicemail yesterday.",
        "We are no longer looking at creator sponsorships.",
        "Sure, send the brief.",
    ):
        assert not LEFT_COMPANY_RE.search(text), text


import pytest

from sellbird.integrations.mail_provider import InboundMessage
from tests.test_outbox_native import (  # noqa: F401  (state is a fixture)
    FakeProvider, make_handler, seed_prospect, state,
)


@pytest.mark.asyncio
async def test_a_left_company_reply_is_suppressed_as_left_company(state):
    await seed_prospect(state, email="jane@acme.example", status="contacted")
    provider = FakeProvider()
    provider.inbound = [InboundMessage(
        provider_id="in1", from_email="jane@acme.example",
        subject="Re: hi", body="I'm no longer at Acme, please reach out to someone else.",
    )]
    await make_handler(state, provider, intent="left_company")._run_native()

    rows = [s for s in await state.list_suppressions() if s["value"] == "jane@acme.example"]
    assert [r["reason"] for r in rows] == ["left_company"]
