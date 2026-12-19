"""SMTP sends file a copy in the mailbox's Sent folder.

An SMTP server relays mail without keeping a copy: mail apps file one in Sent
themselves. Sellbird does the same over IMAP after a successful send, so the
user's mailbox shows what went out. Filing is best effort: the email is
already sent, so a failure there must never turn the send into a failure.
"""

import asyncio
from types import SimpleNamespace
from unittest import mock

from sellbird.integrations import smtp_mail
from sellbird.integrations.smtp_mail import SmtpImapProvider

ENV = SimpleNamespace(
    smtp_host="smtp.example.com", smtp_port=587,
    smtp_username="sender@example.com", smtp_password="pw",
    imap_host="imap.example.com", imap_port=993,
    imap_username="", imap_password="",
)


def _provider():
    cfg = SimpleNamespace(persona=SimpleNamespace(name="Pat Example", email="sender@example.com"))
    with mock.patch.object(smtp_mail, "identity_from_config",
                           return_value=smtp_mail.MailIdentity(address="sender@example.com",
                                                               display_name="Pat Example")):
        return SmtpImapProvider(cfg, ENV)


class FakeImap:
    folders = [b'(\\Drafts \\HasNoChildren) "/" Drafts',
               b'(\\HasNoChildren) "/" INBOX',
               b'(\\Sent \\HasNoChildren) "/" "Sent Items"']

    def __init__(self, *a):
        self.appended = []
        FakeImap.last = self

    def login(self, *a):
        pass

    def list(self):
        return "OK", list(self.folders)

    def append(self, folder, flags, date, data):
        self.appended.append((folder, flags, data))
        return "OK", [b""]

    def logout(self):
        pass


async def _ok_send(*a, **k):
    return None


def _send(provider):
    with mock.patch.object(smtp_mail, "load_signature", return_value=None), \
         mock.patch.object(smtp_mail.aiosmtplib, "send", _ok_send):
        return asyncio.run(provider.send_email("someone@example.org", "Hello", "Body text"))


def test_copy_lands_in_the_special_use_sent_folder():
    with mock.patch.object(smtp_mail.imaplib, "IMAP4_SSL", FakeImap):
        result = _send(_provider())
    assert result.ok
    [(folder, flags, data)] = FakeImap.last.appended
    assert folder == '"Sent Items"'
    assert flags == "(\\Seen)"
    assert b"someone@example.org" in data and b"Body text" in data


def test_falls_back_to_a_folder_named_sent():
    class NoFlags(FakeImap):
        folders = [b'(\\HasNoChildren) "/" INBOX', b'(\\HasNoChildren) "/" Sent']
    with mock.patch.object(smtp_mail.imaplib, "IMAP4_SSL", NoFlags):
        assert _send(_provider()).ok
    assert NoFlags.last.appended[0][0] == '"Sent"'


def test_imap_failure_never_fails_the_send():
    class Down(FakeImap):
        def login(self, *a):
            raise OSError("imap down")
    with mock.patch.object(smtp_mail.imaplib, "IMAP4_SSL", Down):
        assert _send(_provider()).ok
