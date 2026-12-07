"""A bounce that says the whole domain can't take mail (its server refuses
connections, or the domain doesn't exist) blocks the domain, not one address:
everyone else there would bounce too."""

import pytest

from sellbird.integrations.mail_provider import InboundMessage, bounce_is_domain_wide
from tests.test_outbox_native import (  # noqa: F401  (state is a fixture)
    FakeProvider, _now_iso, make_handler, seed_prospect, state,
)

EXCHANGE_NO_CONNECTION = (
    "Delivery has failed to these recipients or groups: jane@acme-old.example "
    "Your message wasn't delivered. Despite repeated attempts to deliver your "
    "message, a connection to the remote server couldn't be made."
)
GMAIL_NO_DOMAIN = (
    "Address not found. Your message wasn't delivered to jane@acme-old.example "
    "because the domain acme-old.example couldn't be found. Check for typos or "
    "unnecessary spaces and try again. DNS Error: DNS type 'mx' lookup of "
    "acme-old.example responded with code NXDOMAIN"
)
GMAIL_NO_MAILBOX = (
    "Address not found. Your message wasn't delivered to jane@acme-old.example "
    "because the address couldn't be found, or is unable to receive mail. "
    "550 5.1.1 The email account that you tried to reach does not exist."
)


@pytest.mark.parametrize("body,want", [
    (EXCHANGE_NO_CONNECTION, True),
    (GMAIL_NO_DOMAIN, True),
    ("The recipient server did not accept our requests to connect.", True),
    (GMAIL_NO_MAILBOX, False),
    ("550 5.1.1 <jane@acme-old.example>: Recipient address rejected: User unknown", False),
    ("Mailbox full", False),
    ("", False),
])
def test_bounce_is_domain_wide(body, want):
    assert bounce_is_domain_wide(body) is want


async def _sent_to(state, pid, email, message_id):
    item = await state.add_outbox_item(
        prospect_id=pid, to_email=email, subject="s", body="b",
        send_at=_now_iso(), status="approved", campaign_id=f"c-{pid}", step=1,
    )
    await state.update_outbox_item(item, status="sent", message_id=message_id,
                                   sent_at=_now_iso())


async def _bounce(state, body):
    jane = await seed_prospect(state, email="jane@acme-old.example", status="contacted")
    await _sent_to(state, jane, "jane@acme-old.example", "<m1@x>")
    bob = await seed_prospect(state, email="bob@acme-old.example", status="queued")
    await state.add_outbox_item(
        prospect_id=bob, to_email="bob@acme-old.example", subject="s", body="b",
        send_at=_now_iso(), status="approved", campaign_id="c-bob", step=1,
    )
    other = await seed_prospect(state, email="ann@elsewhere.example", status="new")
    provider = FakeProvider()
    provider.inbound = [InboundMessage(
        provider_id="b1", from_email="postmaster@outlook.example",
        subject="Undeliverable: hi", body=body, in_reply_to="<m1@x>", is_bounce=True,
    )]
    await make_handler(state, provider)._run_native()
    return jane, bob, other


@pytest.mark.asyncio
async def test_domain_wide_bounce_blocks_the_domain_and_everyone_there(state):
    jane, bob, other = await _bounce(state, EXCHANGE_NO_CONNECTION)

    assert await state.is_suppressed("anyone@acme-old.example")
    assert (await state.get_prospect(bob)).email_status == "invalid"
    assert [i["status"] for i in await state.get_outbox()
            if i["prospect_id"] == bob] == ["cancelled"]
    # Someone at another domain is untouched.
    assert (await state.get_prospect(other)).email_status == "verified"
    assert not await state.is_suppressed("ann@elsewhere.example")


@pytest.mark.asyncio
async def test_mailbox_bounce_blocks_only_that_address(state):
    jane, bob, _ = await _bounce(state, GMAIL_NO_MAILBOX)

    assert (await state.get_prospect(jane)).email_status == "invalid"
    assert not await state.is_suppressed("bob@acme-old.example")
    assert (await state.get_prospect(bob)).email_status == "verified"


@pytest.mark.asyncio
async def test_domain_wide_bounce_never_blocks_a_shared_mail_provider(state):
    jane = await seed_prospect(state, email="jane@gmail.com", status="contacted")
    await _sent_to(state, jane, "jane@gmail.com", "<m1@x>")
    bob = await seed_prospect(state, email="bob@gmail.com", status="queued")
    provider = FakeProvider()
    provider.inbound = [InboundMessage(
        provider_id="b1", from_email="mailer-daemon@googlemail.com",
        subject="Delivery Status Notification (Failure)",
        body=EXCHANGE_NO_CONNECTION, in_reply_to="<m1@x>", is_bounce=True,
    )]
    await make_handler(state, provider)._run_native()

    assert not await state.is_suppressed("bob@gmail.com")
    assert (await state.get_prospect(bob)).email_status == "verified"
