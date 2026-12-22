"""When the sender's own mail service refuses an email (Gmail's outbound spam
filter, or the mailbox hitting its sending limit), the notice looks like a
bounce but says nothing about the recipient. The address stays good, the
email goes back in the queue because it never left, and sending pauses
because the mailbox can't send right now."""

import pytest

from sellbird.agents.handler import BOUNCE_COUNT_KEY, KILL_SWITCH_KEY
from sellbird.integrations.mail_provider import InboundMessage, send_was_refused
from tests.test_outbox_native import (  # noqa: F401  (state is a fixture)
    FakeProvider, _now_iso, make_handler, seed_prospect, state,
)

GMAIL_BLOCKED = (
    "** Message blocked **\n\nYour message to jane@acme.example has been blocked. "
    "See technical details below for more information.\n\nLearn more here: "
    "https://support.google.com/mail/answer/69585\n\nThe response was:\n\n"
    "Message rejected. For more information, go to "
    "https://support.google.com/mail/answer/69585"
)
GMAIL_LIMIT = (
    "You have reached a limit for sending mail. Your message was not sent.\n\n"
    "Hi Jane, quick question about Acme."
)
OUTLOOK_LIMIT = (
    "Your message to jane@acme.example couldn't be delivered. 550 5.1.90 Your "
    "message can't be sent because you've reached your daily limit for message "
    "recipients."
)
GMAIL_NO_MAILBOX = (
    "Address not found. Your message wasn't delivered to jane@acme.example "
    "because the address couldn't be found, or is unable to receive mail. "
    "550 5.1.1 The email account that you tried to reach does not exist."
)
RECIPIENT_POLICY_BLOCK = (
    "** Message blocked ** Your message to jane@acme.example has been blocked. "
    "The response from the remote server was: 550 5.7.1 Message rejected by "
    "recipient policy."
)


@pytest.mark.parametrize("body,want", [
    (GMAIL_BLOCKED, True),
    (GMAIL_LIMIT, True),
    (OUTLOOK_LIMIT, True),
    (GMAIL_NO_MAILBOX, False),
    (RECIPIENT_POLICY_BLOCK, False),
    ("", False),
])
def test_send_was_refused(body, want):
    assert send_was_refused(body) is want


async def _refused(state, body):
    jane = await seed_prospect(state, email="jane@acme.example", status="contacted")
    sent = await state.add_outbox_item(
        prospect_id=jane, to_email="jane@acme.example", subject="s", body="b",
        send_at=_now_iso(), status="approved", campaign_id="c-jane", step=2,
    )
    await state.update_outbox_item(sent, status="sent", message_id="<m2@x>",
                                   sent_at=_now_iso())
    later = await state.add_outbox_item(
        prospect_id=jane, to_email="jane@acme.example", subject="s", body="b",
        send_at=_now_iso(), status="approved", campaign_id="c-jane", step=3,
    )
    provider = FakeProvider()
    provider.inbound = [InboundMessage(
        provider_id="b1", from_email="mailer-daemon@googlemail.com",
        subject="Delivery Status Notification (Failure)", body=body,
        in_reply_to="<m2@x>", is_bounce=True,
    )]
    await make_handler(state, provider)._run_native()
    return jane, sent, later


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [GMAIL_BLOCKED, GMAIL_LIMIT])
async def test_refused_send_keeps_the_address(state, body):
    jane, _, later = await _refused(state, body)

    assert (await state.get_prospect(jane)).email_status == "verified"
    assert not await state.is_suppressed("jane@acme.example")
    assert (await state.get_outbox_item(later))["status"] == "approved"
    assert int(await state.get_setting(BOUNCE_COUNT_KEY) or 0) == 0


@pytest.mark.asyncio
async def test_refused_send_goes_back_in_the_queue(state):
    _, sent, _ = await _refused(state, GMAIL_LIMIT)

    item = await state.get_outbox_item(sent)
    assert item["status"] == "approved"
    assert not item["sent_at"]
    assert await state.count_outbox_sent() == 0


@pytest.mark.asyncio
async def test_refused_send_pauses_sending(state):
    await _refused(state, GMAIL_BLOCKED)

    assert await state.get_setting(KILL_SWITCH_KEY)


@pytest.mark.asyncio
async def test_real_bounce_still_marks_the_address_invalid(state):
    jane, _, _ = await _refused(state, GMAIL_NO_MAILBOX)

    assert (await state.get_prospect(jane)).email_status == "invalid"
    assert await state.is_suppressed("jane@acme.example")
    assert not await state.get_setting(KILL_SWITCH_KEY)
