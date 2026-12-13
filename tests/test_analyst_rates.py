"""Analyst rates use fictional people and actual sent email history."""

import json
from pathlib import Path

import pytest
import pytest_asyncio

from sellbird.agents.analyst import Analyst
from sellbird.state import StateManager


@pytest_asyncio.fixture
async def state(tmp_path):
    state = StateManager(str(tmp_path / "test.db"))
    await state.init_db()
    return state


async def seed(state, emailed=70, optouts=1):
    async with state._connect() as db:
        for i in range(emailed):
            status = "opted_out" if i < optouts else (
                "contacted" if i < optouts + 26 else "replied" if i % 2 else "lost")
            await db.execute(
                "INSERT INTO prospects (id, email, status) VALUES (?, ?, ?)",
                (f"p{i}", f"person{i}@example.com", status),
            )
            for step in (1, 2):
                await db.execute(
                    "INSERT INTO outbox (id, prospect_id, to_email, status, step) "
                    "VALUES (?, ?, ?, 'sent', ?)",
                    (f"sent-{i}-{step}", f"p{i}", f"person{i}@example.com", step),
                )
        for i in range(optouts):
            await db.execute(
                "INSERT INTO conversations (id, prospect_id, intent) "
                "VALUES (?, ?, 'unsubscribe')", (f"reply-{i}", f"p{i}"),
            )
        await db.execute(
            "INSERT INTO prospects (id, email, status) "
            "VALUES ('unsent', 'unsent@example.com', 'new')")
        for status in ('pending_review', 'approved', 'failed', 'cancelled', 'rejected'):
            await db.execute(
                "INSERT INTO outbox (id, prospect_id, status) VALUES (?, 'unsent', ?)",
                (status, status))
        await db.commit()


@pytest.mark.asyncio
async def test_sent_people_survive_status_changes_and_repeat_sends(state):
    await seed(state)
    assert await state.count_ever_emailed() == 70
    assert (await state.count_prospects_by_status())["contacted"] == 26


@pytest.mark.asyncio
async def test_optout_status_and_repeated_unsubscribe_count_once(state):
    await seed(state)
    async with state._connect() as db:
        await db.execute(
            "INSERT INTO conversations (id, prospect_id, intent) "
            "VALUES ('repeat-unsubscribe', 'p0', 'unsubscribe')")
        await db.commit()
    assert await state.count_opted_out_people() == 1
    async with state._connect() as db:
        await db.execute("UPDATE prospects SET status = 'lost' WHERE id = 'p0'")
        await db.execute("UPDATE prospects SET status = 'opted_out' WHERE id = 'p1'")
        await db.commit()
    assert await state.count_opted_out_people() == 2


@pytest.mark.asyncio
@pytest.mark.parametrize('optouts, urgent', [(1, False), (3, True)])
async def test_optout_warning_uses_people_ever_emailed(state, optouts, urgent, caplog):
    await seed(state, optouts=optouts)
    with caplog.at_level("INFO", logger="sellbird.analyst"):
        await Analyst(state).run()
    report = json.loads((Path(state.db_path).parent / 'analytics.json').read_text())
    warnings = [s for s in report['insights'] if s.startswith('URGENT:')]
    assert bool(warnings) is urgent
    assert report['ever_emailed'] == 70
    assert report['opted_out_people'] == optouts
    if urgent:
        assert '4.3%' in warnings[0]
    else:
        assert f"{optouts / report['ever_emailed'] * 100:.1f}%" == '1.4%'
    replied = report['pipeline']['replied']
    assert f"Reply rate: {replied / 70 * 100:.1f}%" in caplog.text
    assert any(f"({replied / 70 * 100:.1f}%)" in s for s in report['insights'])


@pytest.mark.asyncio
@pytest.mark.parametrize('emailed, optouts, urgent', [(0, 0, False), (10, 3, False), (11, 3, True), (50, 1, False)])
async def test_optout_minimum_and_strict_threshold(state, emailed, optouts, urgent):
    await seed(state, emailed=emailed, optouts=optouts)
    await Analyst(state).run()
    report = json.loads((Path(state.db_path).parent / 'analytics.json').read_text())
    assert any(s.startswith('URGENT:') for s in report['insights']) is urgent


def test_reply_rate_uses_ever_emailed_base():
    report = {
        'pipeline': {'new': 20, 'contacted': 26, 'replied': 3},
        'ever_emailed': 70,
        'opted_out_people': 1,
    }
    assert Analyst(None)._generate_insights(report) == [
        'ACTION: Reply rate is low (4.3%, benchmark 5-10%). '
        'Rewrite email 1 in prompts/writer.md with a sharper observation, '
        'and test 2-3 new subject lines via skills/email_frameworks.md.'
    ]


def test_other_insights_keep_their_text():
    report = {
        'pipeline': {'new': 20, 'contacted': 26, 'replied': 7},
        'ever_emailed': 70,
        'opted_out_people': 1,
        'intents': {'escalate': 1, 'interested': 2, 'objection': 4},
        'stages': {'engaged': 4},
        'campaigns': [{'name': 'Example A', 'reply_rate': 10},
                      {'name': 'Example B', 'reply_rate': 5}],
    }
    assert Analyst(None)._generate_insights(report) == [
        "HUMAN NEEDED: 1 conversation(s) escalated (angry/legal). "
        "Review conversations with status 'needs_human' in the dashboard before "
        "any further sending to those domains.",
        'ACTION: 57% of replies are objections. Add the '
        'recurring objections to objection_responses in sellbird.yaml and '
        'skills/objection_handling.md, or narrow targeting to better-fit accounts.',
        'Interest rate: 7.7% of contacted prospects show interest (2 of 26).',
        "ACTION: 'Example A' (10% replies) beats 'Example B' (5%). Reuse the winner's "
        'angle and subject-line style for the next campaign; pause or rewrite the loser.',
        'ACTION: Prospects engage but none reach closing. Update prompts/handler.md '
        'CLOSING guidance to propose specific meeting times earlier (by message 2).',
    ]
