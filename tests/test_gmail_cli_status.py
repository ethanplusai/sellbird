"""`sellbird gmail` shows what is missing before it does anything."""

import argparse
from types import SimpleNamespace

import pytest

from sellbird import cli
from sellbird.integrations import gmail


def _env(client_id="", client_secret=""):
    return SimpleNamespace(gmail_client_id=client_id, gmail_client_secret=client_secret)


@pytest.mark.parametrize("token, expected", [
    (None, "authorized:    no"),
    ({"refresh_token": "placeholder"}, "authorized:    yes"),
])
def test_status_reports_the_saved_sign_in_without_printing_secrets(
        monkeypatch, capsys, token, expected):
    monkeypatch.setattr(gmail, "_load_token", lambda: token)
    cli._print_gmail_status(_env("placeholder-id", "placeholder-secret"))
    out = capsys.readouterr().out
    assert expected in out
    assert "placeholder" not in out


def test_auth_stops_when_the_oauth_client_is_missing(monkeypatch, capsys):
    monkeypatch.setattr("sellbird.config.load_env", lambda: _env())
    monkeypatch.setattr(gmail, "_load_token", lambda: None)

    def never(*args, **kwargs):
        raise AssertionError("sign-in must not start")

    monkeypatch.setattr(gmail, "run_auth_flow", never)
    with pytest.raises(SystemExit) as stopped:
        cli.cmd_gmail(argparse.Namespace(gmail_action="auth"))
    assert stopped.value.code == 1
    out = capsys.readouterr().out
    assert "Blocked" in out and "MISSING (GMAIL_CLIENT_ID)" in out
