"""SMTP sends file a copy in the mailbox's Sent folder, as webmail would.

Most SMTP servers don't keep one, so a person checking Sent saw nothing.
"""

from email.utils import parsedate_to_datetime
from types import SimpleNamespace

import pytest

from sellbird.integrations import smtp_mail
from sellbird.integrations.mail_provider import MailIdentity

pytestmark = pytest.mark.real_sent_copy


class FakeImap:
    instances = []

    def __init__(self, host, port, folders):
        self.folders, self.appended = folders, []
        FakeImap.instances.append(self)

    def login(self, user, password):
        pass

    def list(self):
        return "OK", self.folders

    def append(self, folder, flags, when, raw):
        self.appended.append((folder, flags, raw))
        return "OK", [b""]

    def logout(self):
        pass


def provider(monkeypatch, folders, host="smtp.example.org"):
    FakeImap.instances = []
    monkeypatch.setattr(smtp_mail.imaplib, "IMAP4_SSL",
                        lambda h, p: FakeImap(h, p, folders))

    async def fake_send(msg, **kw):
        pass

    monkeypatch.setattr(smtp_mail.aiosmtplib, "send", fake_send)
    config = SimpleNamespace(persona=SimpleNamespace(name="Sam", email="sales@example.org"),
                             channels=SimpleNamespace(email=SimpleNamespace(signature=None)))
    return smtp_mail.SmtpImapProvider(
        config, SimpleNamespace(), identity=MailIdentity("sales@example.org", "Sam"),
        smtp=smtp_mail.SmtpSettings(host=host, username="sales@example.org", password="pw"))


@pytest.mark.asyncio
async def test_copy_goes_to_the_folder_flagged_sent(monkeypatch):
    p = provider(monkeypatch, [b'(\\HasNoChildren \\Trash) "/" Trash',
                               b'(\\HasNoChildren \\Sent) "." "INBOX.Sent Items"'])
    assert (await p.send_email("lee@example.net", "Hello", "Hi.")).ok
    folder, flags, raw = FakeImap.instances[0].appended[0]
    assert folder == '"INBOX.Sent Items"' and flags == r"(\Seen)"
    assert b"lee@example.net" in raw


@pytest.mark.asyncio
async def test_falls_back_to_a_folder_named_sent(monkeypatch):
    p = provider(monkeypatch, [b'(\\HasNoChildren) "/" INBOX', b'(\\HasNoChildren) "/" Sent'])
    await p.send_email("lee@example.net", "Hello", "Hi.")
    assert FakeImap.instances[0].appended[0][0] == "Sent"


@pytest.mark.asyncio
async def test_a_failed_copy_never_fails_the_send(monkeypatch):
    p = provider(monkeypatch, [b'(\\HasNoChildren) "/" INBOX'])  # no Sent folder
    assert (await p.send_email("lee@example.net", "Hello", "Hi.")).ok


@pytest.mark.asyncio
async def test_gmail_files_its_own_copy(monkeypatch):
    p = provider(monkeypatch, [b'(\\Sent) "/" Sent'], host="smtp.gmail.com")
    await p.send_email("lee@example.net", "Hello", "Hi.")
    assert FakeImap.instances == []


@pytest.mark.asyncio
async def test_every_email_carries_a_date(monkeypatch):
    p = provider(monkeypatch, [])
    sent = []

    async def fake_send(msg, **kw):
        sent.append(msg)

    monkeypatch.setattr(smtp_mail.aiosmtplib, "send", fake_send)
    await p.send_email("lee@example.net", "Hello", "Hi.")
    assert parsedate_to_datetime(sent[0]["Date"]).tzinfo is not None
