"""DMARC aggregate reports must not enter bounce or reply handling."""
from unittest.mock import AsyncMock

import pytest

from sellbird.integrations.mail_provider import looks_like_bounce
from tests.test_outbox_native import state


@pytest.mark.parametrize("subject", [
    "DMARC Aggregate Report for example.com",
    "Report Domain: example.com Submitter: example.net Report-ID: 123",
])
@pytest.mark.parametrize("sender", ["mailer-daemon@example.net", "postmaster@example.net"])
def test_dmarc_subject_is_not_a_bounce(sender, subject):
    assert not looks_like_bounce(sender, subject)


@pytest.mark.parametrize("sender", ["mailer-daemon@example.net", "postmaster@example.net"])
def test_real_dsn_still_is_a_bounce(sender):
    assert looks_like_bounce(sender, "Delivery Status Notification (Failure)")


@pytest.mark.parametrize("extension", ["xml.gz", "zip"])
def test_aggregate_attachment_is_not_a_bounce(extension):
    assert not looks_like_bounce("postmaster@example.net", "Daily report", (
        f"example.net!example.com!1700000000!1700086400.{extension}",
    ))


def test_unrelated_zip_does_not_hide_a_dsn():
    assert looks_like_bounce("postmaster@example.net", "Delivery failure", ("documents.zip",))


@pytest.mark.asyncio
async def test_handler_consumes_report_without_bounce_or_reply(state):
    from tests.test_outbox_native import FakeProvider, make_handler
    from sellbird.integrations.mail_provider import InboundMessage

    provider = FakeProvider()
    provider.inbound = [InboundMessage(
        provider_id="report-1", from_email="postmaster@example.net",
        subject="DMARC aggregate report", body="Daily summary",
    )]
    handler = make_handler(state, provider)
    handler._handle_bounce = AsyncMock()
    handler._process_reply = AsyncMock()
    await handler._run_native()
    handler._handle_bounce.assert_not_awaited()
    handler._process_reply.assert_not_awaited()
    assert await state.is_reply_processed("report-1")


@pytest.mark.parametrize("provider", ["smtp", "gmail", "microsoft"])
@pytest.mark.parametrize("extension", ["xml.gz", "zip"])
def test_provider_preserves_aggregate_attachment(provider, extension):
    name = f"example.net!example.com!1700000000!1700086400.{extension}"
    if provider == "smtp":
        from email.message import EmailMessage
        from sellbird.integrations.smtp_mail import SmtpImapProvider
        raw = EmailMessage()
        raw["From"] = "postmaster@example.net"
        raw["Subject"] = "Daily report"
        raw["Message-ID"] = "<report@example.net>"
        raw.set_content("Daily summary")
        raw.add_attachment(b"fictional report", maintype="application",
                           subtype="octet-stream", filename=name)
        msg = SmtpImapProvider._parse_rfc822(raw.as_bytes())
    elif provider == "gmail":
        from sellbird.integrations.gmail import GmailProvider
        msg = GmailProvider._parse_message({"id": "report", "payload": {
            "headers": [{"name": "From", "value": "postmaster@example.net"},
                        {"name": "Subject", "value": "Daily report"}],
            "parts": [{"parts": [{"filename": name}]}],
        }})
    else:
        from sellbird.integrations.microsoft import MicrosoftProvider
        msg = MicrosoftProvider._parse_message({
            "id": "report", "from": {"emailAddress": {"address": "postmaster@example.net"}},
            "subject": "Daily report", "attachments": [{"name": name}],
        })
    assert msg.attachment_names == (name,)
    assert not msg.is_bounce
