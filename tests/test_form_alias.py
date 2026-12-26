from email.message import EmailMessage
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from sellbird.config import InboundConfig
from sellbird.form_mail import is_form_notification
from sellbird.integrations.mail_provider import MailIdentity
from sellbird.integrations.smtp_mail import SmtpImapProvider
from tests.test_inbound_leads import _form_handler
from tests.test_outbox_native import state


def notification(recipient="hello@example.org", sender="form@example.org", subject="Site enquiry: Lee"):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, recipient, subject
    msg["Reply-To"] = "lee@college.example"
    msg["Message-ID"] = "<submission-123@example.org>"
    msg.set_content("New enquiry")
    msg.add_alternative(
        "<table><tr><td>Name</td><td>Lee Park</td></tr>"
        "<tr><td>Organization</td><td>City College</td></tr>"
        "<tr><td>Email</td><td>fallback@example.org</td></tr></table>"
        "<p>Message</p><p>Can we see a demo?<br>Time: Monday</p>", subtype="html")
    return msg.as_bytes()


@pytest.mark.asyncio
async def test_form_alias_read_even_when_opened_and_draft_held(state, monkeypatch):
    settings = dict(form_recipient="hello@example.org", form_senders=["form@example.org"],
                    form_subject_prefix="Site enquiry:")
    provider = SmtpImapProvider(SimpleNamespace(inbound=InboundConfig(**settings)), SimpleNamespace(),
                                identity=MailIdentity("sales@example.org", "Sam"))
    conn = MagicMock()
    conn.search.side_effect = [("OK", [b"1"]), ("OK", [b"1 2 3 4"])]
    conn.fetch.side_effect = [("OK", [(b"", raw)]) for raw in (
        notification(), notification(sender="notform@example.org"),
        notification(recipient="nothello@example.org"), notification(subject="Receipt"))]
    monkeypatch.setattr("imaplib.IMAP4_SSL", lambda *args: conn)
    found = await provider.get_replies()
    assert len(found) == 1
    assert all(call.args[1] == "(BODY.PEEK[])" for call in conn.fetch.call_args_list)
    for _ in range(2):
        assert await _form_handler(state, found, **settings)._run_native()
    lead, = await state.get_leads()
    assert lead["email"] == "lee@college.example"
    assert lead["company"] == "City College" and lead["name"] == "Lee Park"
    assert "Can we see a demo?" in lead["message"] and "Time: Monday" in lead["message"]
    assert lead["answer_status"] == "pending_review"
    assert len(await state.get_outbox(status="pending_review")) == 1


@pytest.mark.parametrize("raw", [notification(recipient="other@example.org"), notification(subject="Receipt")])
def test_unread_mail_must_also_match_the_alias_and_prefix(raw):
    cfg = SimpleNamespace(inbound=InboundConfig(form_senders=["form@example.org"],
                                                form_recipient="hello@example.org",
                                                form_subject_prefix="Site enquiry:"))
    message = SmtpImapProvider._parse_rfc822(raw)
    assert not is_form_notification(message.from_email, cfg, message=message, provider="smtp")
