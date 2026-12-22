"""SMTP sends keep a copy in the mailbox's Sent folder (IMAP APPEND)."""

from types import SimpleNamespace

import pytest

from sellbird.integrations import smtp_mail

pytestmark = pytest.mark.sent_copy


class FakeImap:
    instances: list = []
    folders = [
        b'(\\HasChildren) "." INBOX',
        b'(\\HasNoChildren \\Trash) "." INBOX.Trash',
        b'(\\HasNoChildren \\Sent) "." INBOX.Sent',
    ]
    fail_login = False

    def __init__(self, host, port, timeout=None):
        self.host, self.appended, self.logged_out = host, [], False
        FakeImap.instances.append(self)

    def login(self, user, password):
        if FakeImap.fail_login:
            raise OSError("login refused")

    def list(self):
        return "OK", list(FakeImap.folders)

    def append(self, mailbox, flags, date_time, message):
        self.appended.append((mailbox, flags, message))
        return "OK", [b"APPEND completed"]

    def logout(self):
        self.logged_out = True


@pytest.fixture
def fake(monkeypatch):
    FakeImap.instances = []
    FakeImap.fail_login = False
    FakeImap.folders = list(FakeImap.folders)
    sent = []

    async def fake_send(msg, **kwargs):
        sent.append(msg)

    monkeypatch.setattr(smtp_mail.aiosmtplib, "send", fake_send)
    monkeypatch.setattr(smtp_mail.imaplib, "IMAP4_SSL", FakeImap)
    monkeypatch.setattr(smtp_mail, "load_signature", lambda config: None)
    return sent


def provider(host="smtp.sender.example", save=True):
    cfg = SimpleNamespace(
        persona=SimpleNamespace(name="Sam", email="sam@sender.example", company="Acme"),
        channels=SimpleNamespace(email=SimpleNamespace(save_to_sent=save)),
    )
    env = SimpleNamespace(smtp_host=host, smtp_port=587,
                          smtp_username="sam@sender.example", smtp_password="x")
    return smtp_mail.SmtpImapProvider(cfg, env)


@pytest.mark.asyncio
async def test_a_sent_email_is_copied_to_the_flagged_sent_folder(fake):
    result = await provider().send_email("jane@acme.example", "hello", "Hi Jane.")

    assert result.ok
    (imap,) = FakeImap.instances
    (mailbox, flags, raw) = imap.appended[0]
    assert mailbox == '"INBOX.Sent"' and flags == "(\\Seen)"
    assert result.message_id.encode() in raw and b"Hi Jane." in raw
    assert imap.logged_out


@pytest.mark.asyncio
async def test_a_sent_folder_is_found_by_name_without_the_flag(fake):
    FakeImap.folders = [b'(\\HasNoChildren) "/" INBOX', b'(\\HasNoChildren) "/" "Sent Items"']

    await provider().send_email("jane@acme.example", "hello", "Hi Jane.")

    assert FakeImap.instances[0].appended[0][0] == '"Sent Items"'


@pytest.mark.asyncio
async def test_no_sent_folder_means_no_copy_and_the_send_still_counts(fake):
    FakeImap.folders = [b'(\\HasNoChildren) "/" INBOX']

    result = await provider().send_email("jane@acme.example", "hello", "Hi Jane.")

    assert result.ok and FakeImap.instances[0].appended == []


@pytest.mark.asyncio
async def test_a_failed_copy_never_fails_the_send(fake):
    FakeImap.fail_login = True

    result = await provider().send_email("jane@acme.example", "hello", "Hi Jane.")

    assert result.ok and len(fake) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("host", ["smtp.gmail.com", "smtp.office365.com", "smtp-mail.outlook.com"])
async def test_servers_that_keep_their_own_copy_are_skipped(fake, host):
    result = await provider(host=host).send_email("jane@acme.example", "hello", "Hi Jane.")

    assert result.ok and FakeImap.instances == []


@pytest.mark.asyncio
async def test_the_copy_can_be_turned_off(fake):
    result = await provider(save=False).send_email("jane@acme.example", "hello", "Hi Jane.")

    assert result.ok and FakeImap.instances == []


@pytest.mark.asyncio
async def test_a_failed_send_saves_no_copy(fake, monkeypatch):
    async def refuse(msg, **kwargs):
        raise smtp_mail.aiosmtplib.SMTPRecipientsRefused([])

    monkeypatch.setattr(smtp_mail.aiosmtplib, "send", refuse)

    result = await provider().send_email("jane@acme.example", "hello", "Hi Jane.")

    assert not result.ok and FakeImap.instances == []
