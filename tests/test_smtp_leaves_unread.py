"""Reading replies over IMAP must not mark the owner's mail as read."""
from types import SimpleNamespace

from sellbird.integrations import smtp_mail


def test_fetch_leaves_mail_unread(monkeypatch):
    seen = set()

    class Conn:
        def __init__(self, *a, **k): pass
        def login(self, *a): pass
        def select(self, *a, **k): return "OK", [b"1"]
        def logout(self): pass
        def search(self, *a): return "OK", [b"" if b"1" in seen else b"1"]

        def fetch(self, msg_id, what):
            if "PEEK" not in what:  # what a real server does
                seen.add(msg_id)
            return "OK", [(b"1", b"From: a@example.com\r\nMessage-ID: <1@example.com>\r\nSubject: Hi\r\n\r\nHello")]

    monkeypatch.setattr(smtp_mail.imaplib, "IMAP4_SSL", Conn)
    provider = smtp_mail.SmtpImapProvider.__new__(smtp_mail.SmtpImapProvider)
    provider.__dict__.update(vars(SimpleNamespace(
        imap_host="h", imap_port=993, imap_user="u", imap_pass="p")))

    first = provider._fetch_unseen(50)
    assert [m.from_email for m in first] == ["a@example.com"]
    assert first[0].body.strip() == "Hello"
    assert not seen
