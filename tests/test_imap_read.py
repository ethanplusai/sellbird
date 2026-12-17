"""The IMAP reader sees replies the user already opened, and opens nothing itself.

It used to search UNSEEN and fetch RFC822, which marks a message read. A reply
read on a phone first was never seen (its follow-ups kept going, an opt-out was
missed), and one left for later when the model was down was already marked read.
"""
from types import SimpleNamespace

import pytest

from sellbird.integrations import smtp_mail
from sellbird.integrations.mail_provider import MailIdentity


def _raw(n, frm="pat@example.com", subject="Re: hello"):
    return (f"From: Pat <{frm}>\r\nTo: sales@example.org\r\nSubject: {subject}\r\n"
            f"Message-ID: <m{n}@example.com>\r\nIn-Reply-To: <out{n}@example.org>\r\n"
            f"\r\nThanks, tell me more.\r\n").encode()


class FakeImap:
    """An inbox of (uid, raw, seen) messages that records what was asked."""

    instances = []

    def __init__(self, *a, **k):
        self.messages = [(b"1", _raw(1), True), (b"2", _raw(2), False)]
        self.commands = []
        self.readonly = None
        FakeImap.instances.append(self)

    def login(self, user, password):
        pass

    def select(self, mailbox="INBOX", readonly=False):
        self.readonly = readonly
        return "OK", [b"2"]

    def search(self, *args):  # the old UNSEEN path must not be used
        raise AssertionError("search() is not used; uid('SEARCH') is")

    def fetch(self, *args):
        raise AssertionError("fetch() is not used; uid('FETCH') is")

    def uid(self, command, *args):
        self.commands.append((command.upper(), args))
        if command.upper() == "SEARCH":
            return "OK", [b" ".join(u for u, _, _ in self.messages)]
        if command.upper() == "FETCH":
            uid, what = args
            assert "PEEK" in what.upper(), "a fetch must not mark the message read"
            raw = next(r for u, r, _ in self.messages if u == uid)
            return "OK", [(b"%s (UID %s BODY[] {%d}" % (uid, uid, len(raw)), raw), b")"]
        raise AssertionError(command)

    def logout(self):
        pass


def _provider(monkeypatch):
    FakeImap.instances.clear()
    monkeypatch.setattr(smtp_mail.imaplib, "IMAP4_SSL", FakeImap)
    settings = smtp_mail.SmtpSettings(host="smtp.example.org", username="sales@example.org",
                                      password="pw", imap_host="imap.example.org")
    return smtp_mail.SmtpImapProvider(SimpleNamespace(), SimpleNamespace(),
                                      identity=MailIdentity("sales@example.org", "Sam"),
                                      smtp=settings)


@pytest.mark.asyncio
async def test_already_read_replies_are_returned(monkeypatch):
    replies = await _provider(monkeypatch).get_replies()
    assert [r.message_id for r in replies] == ["<m1@example.com>", "<m2@example.com>"]
    assert replies[0].in_reply_to == "<out1@example.org>"


@pytest.mark.asyncio
async def test_reading_marks_nothing_read(monkeypatch):
    await _provider(monkeypatch).get_replies()
    conn = FakeImap.instances[-1]
    assert conn.readonly is True
    fetches = [args for cmd, args in conn.commands if cmd == "FETCH"]
    assert fetches and all("PEEK" in what for _, what in fetches)


@pytest.mark.asyncio
async def test_search_looks_back_a_week_not_at_unseen(monkeypatch):
    await _provider(monkeypatch).get_replies()
    [(cmd, args)] = [c for c in FakeImap.instances[-1].commands if c[0] == "SEARCH"]
    assert "SINCE" in args and "UNSEEN" not in args


@pytest.mark.asyncio
async def test_a_failed_search_is_an_error_not_an_empty_inbox(monkeypatch):
    provider = _provider(monkeypatch)

    def bad_uid(self, command, *args):
        return "NO", [b"server busy"]

    monkeypatch.setattr(FakeImap, "uid", bad_uid)
    with pytest.raises(smtp_mail.ImapReadError):
        await provider.get_replies()
