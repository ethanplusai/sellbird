"""Scheduled (owner 2026-12-22): «deberíamos tener una sección de Programados para ver cómo
van saliendo <= Esto es clave y estamos a ciegas». Outbound's «Approved and scheduled»
always shows, empty or not, with how many went out today against the daily cap."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_campaign_approve import client, run  # noqa: F401  (client is a fixture)

APP = Path(__file__).resolve().parent.parent / "sellbird" / "web" / "app.js"


def test_the_outbox_says_how_many_went_out_today_and_the_cap(client):
    state, http = client
    got = http.get("/api/outbox").json()
    assert got["sent_today"] == 0
    assert "daily_limit" in got


def _node(expr):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    src = APP.read_text(encoding="utf-8")
    parts = [re.search(p, src, re.S | re.M).group(0) for p in (
        r"^function escHtml\(.*?^}\n", r"^function formatDate\(.*?^}\n", r"^function scheduledToday\(.*?^}\n")]
    return subprocess.run([node, "-e", "\n".join(parts) + f"\nprocess.stdout.write(String({expr}));"],
                          capture_output=True, text=True, encoding="utf-8", check=True, timeout=30).stdout


def test_scheduled_shows_sent_today_against_the_cap_and_the_next_send():
    out = _node("scheduledToday({sent_today: 3, daily_limit: 200, approved: "
                "[{send_at: '2026-12-22T15:00:00'}, {send_at: '2026-12-22T14:30:00'}]})")
    assert "Sent today: 3 of 200" in out and "Next send" in out
    assert _node("scheduledToday({sent_today: 0, daily_limit: 200, approved: []})").count("Next send") == 0


def test_scheduled_is_drawn_even_when_nothing_is_scheduled():
    src = APP.read_text(encoding="utf-8")
    assert "if ((!rows || !rows.length) && !empty) return '';" in src
    sched = src.split("table('Approved and scheduled', data.approved,", 1)[1].split("table('Risky'", 1)[0]
    assert "scheduledToday(data)" in sched and "Nothing scheduled right now." in sched
