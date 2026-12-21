"""The dashboard in Spanish: i18n.js + i18n-es.js translate what app.js draws.

Every Outbound text has Spanish, short labels stay short (so nothing spills out of
its button, tab or badge), and English stays untouched when English is chosen.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "sellbird" / "web"

# What Outbound draws, as the browser showed it (sections open, one draft open).
OUTBOUND = [
    "Stopped", "Today", "Outbound", "Inbound", "People", "Calendar", "Numbers", "Set up",
    "Pause all sending", "Waiting for you", "Replies", "Campaigns", "Find businesses", "Signals",
    "Approval mode", "Every email Sellbird writes waits here until you approve it.", "About autopilot",
    "Add your postal address", "Add your address",
    "Cold emails are going out without a postal address. US law (CAN-SPAM) asks for both in every cold email.",
    "Drafts", "Approved and scheduled", "Recently sent", "Didn't send", "Only you",
    "See the calendar", "Open the numbers", "Check your inboxes", "Show more",
    "To", "Step", "Subject", "Sends", "Sent", "Status", "Reason", "Updated",
    "Reply", "Approve", "Edit", "Skip", "Cancel", "Yes, skip all", "Why this person:",
    "no reason was recorded for this one, so check their site before you approve.",
    "Keys:", "move,", "approve,", "edit,", "skip.", "Through Sellbird", "Nothing to review",
    "161 waiting", "the first 100 of 161", "Skip all 161", "Approve all 161", "Email 2", "2m ago",
    "What Claude did here", "Ask Claude to change it",
    "wrote 161 emails that are waiting for you. Each one says why that person, so you can decide in a minute.",
    "Skip all 161 drafts? They won't be sent.",
    "Risky", "Campaign", "Approve failed.",
    "Approved 3 risky address(es). Their first email goes out on schedule.",
]

LEAD_RULES_HELD = ("Sellbird drafts a first answer to each lead, up to 50 a day, and every one waits for you, even on autopilot."
                   " Sellbird hosts no forms and needs no public address.")
LEAD_RULES_MODE = ("First answers are left to you or your agent, following your sending mode."
                   " Sellbird hosts no forms and needs no public address.")

REPLIES_INBOUND_TODAY = [LEAD_RULES_HELD, LEAD_RULES_MODE,
    "Every reply to your outreach, and how Sellbird handled it. Drafted answers wait for you in the Outbox.",
    "Needs you", "Open", "Awaiting reply", "Closed", "All", "Out of office", "Outreach", "Wrong person",
    "Them · 39m ago", "Them · Dec 18", "Camilo · Dec 17", "Dec 16",
    "Sellbird handed this to you. Reply here or from your inbox, then:", "Hand back to Sellbird", "Close",
    "Sellbird drafted a reply · waiting for you", "Review in Outbox", "Close conversation", "Filter conversations",
    "Write your reply…", "Send to Outbox",
    "All answered", "Mentions", "Set up leads from your website", "1 of 3 done", "Copy the address",
    "Send a test", "Check again", "Add a lead by hand", "Email", "Name", "Phone", "Add lead", "Earlier", "Answered",
    "2 need you", "People found", "this week", "Emails sent", "Conversations", "Waiting on you",
    "161 to approve · 9 handed to you", "Finish setting up", "3 of 9 done", "Install Sellbird", "How to install",
    "Run: pip install -e .", "3 more steps in Set up", "9 conversations need you", "161 emails waiting for approval",
    "14 live conversations", "What Claude did", "Show all", "Today, 2 waiting", "Outbound, 170 waiting",
    "found 96 people, wrote 271 emails and sent 88 emails you approved in the last day. 161 emails are waiting for your OK.",
]

# Labels that sit in a button, tab, chip or badge: Spanish may not grow much past the English.
SHORT = [
    "Stopped", "Today", "Outbound", "Inbound", "People", "Calendar", "Numbers", "Set up",
    "Pause all sending", "Waiting for you", "Replies", "Campaigns", "Find businesses", "Signals",
    "Add your address", "Drafts", "Approved and scheduled", "Recently sent", "Didn't send", "Only you",
    "See the calendar", "Open the numbers", "Check your inboxes", "Show more", "Reply", "Approve",
    "Edit", "Skip", "Cancel", "Yes, skip all", "161 waiting", "Skip all 161", "Approve all 161", "Email 2",
    "Needs you", "Open", "Awaiting reply", "Closed", "All", "Hand back to Sellbird", "Close", "Review in Outbox",
    "Send to Outbox", "Copy the address", "Send a test", "Check again", "Add lead", "Show all", "How to install",
    "Out of office", "Wrong person", "Outreach", "Leads", "Mentions",
]


def _tr(lang, texts):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    stub = (
        "globalThis.window = globalThis; window.addEventListener = () => {}; window.parent = null;"
        "globalThis.location = {search: '?lang=" + lang + "'};"
        "const _ls = {}; globalThis.localStorage = {getItem: k => _ls[k] ?? null, setItem: (k, v) => { _ls[k] = v; }};"
        "globalThis.navigator = {language: 'en-US'};"
        "globalThis.document = {readyState: 'complete', documentElement: {}, body: null};"
        "globalThis.MutationObserver = class { observe() {} };"
    )
    src = stub + (WEB / "i18n-es.js").read_text(encoding="utf-8") + "\n" + (WEB / "i18n.js").read_text(encoding="utf-8")
    call = "\nprocess.stdout.write(JSON.stringify(" + json.dumps(texts) + ".map(t => window.sellbirdI18n.tr(t))));"
    out = subprocess.run([node, "-e", src + call], capture_output=True, text=True, encoding="utf-8",
                         check=True, timeout=30).stdout
    return dict(zip(texts, json.loads(out)))


def test_the_page_loads_the_spanish_before_the_app():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    es, i18n, app = (html.index('src="/static/' + f + '"') for f in ("i18n-es.js", "i18n.js", "app.js"))
    assert es < i18n < app


def test_every_outbound_text_has_spanish():
    got = _tr("es", OUTBOUND)
    missing = [en for en, es in got.items() if es == en]
    assert not missing, missing


def test_every_replies_inbound_and_today_text_has_spanish():
    got = _tr("es", REPLIES_INBOUND_TODAY)
    missing = [en for en, es in got.items() if es == en]
    assert not missing, missing


def test_dates_names_and_both_lead_rules_read_right():
    got = _tr("es", ["Them · 39m ago", "Camilo · Dec 17", LEAD_RULES_HELD, LEAD_RULES_MODE])
    assert got["Them · 39m ago"] == "Ellos · hace 39 min"
    assert got["Camilo · Dec 17"] == "Camilo · 17 dic"          # a person's name is never translated
    assert "hasta 50 al día, y cada una te espera, incluso con piloto automático." in got[LEAD_RULES_HELD]
    assert "Las primeras respuestas quedan para ti o tu agente, según tu modo de envío." in got[LEAD_RULES_MODE]


def test_numbers_and_names_survive_the_translation():
    got = _tr("es", ["Approve all 161", "What Claude did here", "the first 100 of 161", "  Drafts  "])
    assert got["Approve all 161"] == "Aprobar todos (161)"
    assert got["What Claude did here"] == "Lo que hizo Claude aquí"
    assert got["the first 100 of 161"] == "los primeros 100 de 161"
    assert got["  Drafts  "] == "  Borradores  "          # the spacing around it is kept


def test_short_labels_stay_short_so_nothing_spills_out_of_its_box():
    got = _tr("es", SHORT)
    long = {en: es for en, es in got.items() if len(es) > len(en) * 1.25 + 6}
    assert not long, long


def test_english_and_unknown_text_stay_as_written():
    assert _tr("en", ["Drafts", "Approve all 161"]) == {"Drafts": "Drafts", "Approve all 161": "Approve all 161"}
    assert _tr("es", ["Quick idea for Example Co"]) == {"Quick idea for Example Co": "Quick idea for Example Co"}


def test_every_pattern_is_anchored_so_it_never_rewrites_part_of_a_sentence():
    src = (WEB / "i18n-es.js").read_text(encoding="utf-8")
    for pat in re.findall(r"\[/(.+?)/,", src):
        assert pat.startswith("^") and pat.endswith("$"), pat
