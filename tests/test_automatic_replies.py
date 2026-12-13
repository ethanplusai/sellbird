"""Automatic replies preserve sales state and the queued sequence."""
import pytest

from tests.test_company_stop import _person, _queued, _company
from tests.test_outbox_native import state, FakeProvider, InboundMessage, make_handler, make_sender


@pytest.mark.asyncio
@pytest.mark.parametrize('text,subject,headers,kind,action', [
    ('This mailbox is not being monitored, please contact our office directly at 202-555-0142',
     'Automatic reply: hello', {'Auto-Submitted': 'auto-generated'}, 'not_monitored', 'find_another_address'),
    ('I am out of office and will return on December 20, 2099.', 'Re: hello', {},
     'out_of_office', ''),
    ('Alex is no longer with the company.', 'Automatic reply: hello', {},
     'left_company', 'find_replacement'),
])
async def test_automatic_reply_preserves_sequence(state, text, subject, headers, kind, action):
    cid = await _company(state)
    pid = await _person(state, 'alex@acme.com', cid)
    colleague = await _person(state, 'sam@acme.com', cid)
    queued = await _queued(state, pid, 'alex@acme.com')
    other = await _queued(state, colleague, 'sam@acme.com')
    before = await state.person_record(pid)
    queued_before = await state.get_outbox_item(queued)
    provider = FakeProvider()
    provider.inbound = [InboundMessage(provider_id='auto-1', from_email='alex@acme.com',
                                      body=text, subject=subject, headers=headers)]
    await make_handler(state, provider, intent='ooo')._run_native()
    assert await state.get_outbox_item(queued) == queued_before
    person = await state.get_prospect(pid)
    after = await state.person_record(pid)
    assert person.status == 'contacted'
    assert after['person']['stage'] == before['person']['stage']
    assert after['stage_events'] == before['stage_events']
    assert person.auto_reply_kind == kind
    assert person.contact_action == action
    if kind == 'not_monitored':
        assert person.email_status == 'not_monitored'
    if kind == 'out_of_office':
        assert person.followup_hold_until == '2099-12-21T00:00:00'
    for item in (queued, other):
        assert (await state.get_outbox_item(item))['status'] == 'approved'
    convos = await state.get_conversations_by_status('closed')
    assert len(convos) == 1
    assert convos[0].automatic and convos[0].kind == kind and convos[0].intent == 'ooo'
    assert await state.get_conversations_by_status('needs_human') == []
    sender = make_sender(state, FakeProvider())
    blocked = await sender._blocked(await state.get_outbox_item(queued), person, False)
    assert blocked is not None
    assert blocked[0] == ('approved' if kind == 'out_of_office' else 'cancelled')


@pytest.mark.asyncio
async def test_human_quoting_automatic_line_is_real_reply(state):
    pid = await _person(state, 'alex@acme.com')
    queued = await _queued(state, pid, 'alex@acme.com')
    handler = make_handler(state, FakeProvider(), intent='question')
    await handler._process_reply('alex@acme.com',
        'Can you explain your service?\n\nOn Monday, Alex wrote:\n> Automatic reply: out of office\n'
        '> This mailbox is not being monitored.', '', reply_meta={'subject': 'Re: hello'})
    assert (await state.get_prospect(pid)).status == 'replied'
    assert (await state.get_outbox_item(queued))['status'] == 'cancelled'
    assert not (await state.get_prospect(pid)).auto_reply_kind


@pytest.mark.parametrize('headers', [
    {'Auto-Submitted': 'auto-generated'}, {'auto-submitted': 'auto-replied'},
    {'X-Autoreply': 'yes'}, {'X-Autorespond': 'yes'},
    {'Precedence': 'auto_reply'}, {'Precedence': 'bulk'}, {'Precedence': 'junk'},
])
def test_automatic_headers(headers):
    from sellbird.automatic_replies import automatic_message
    assert automatic_message({'headers': headers})


@pytest.mark.parametrize('subject', ['Automatic reply: hi', 'Auto: hi', 'Autoreply: hi',
                                     'Out of office', 'Undeliverable: hi'])
def test_automatic_subjects(subject):
    from sellbird.automatic_replies import automatic_message
    assert automatic_message({'subject': subject})


def test_normal_headers_and_quoted_subtype_are_not_automatic_evidence():
    from sellbird.automatic_replies import automatic_message, automatic_kind, new_message_text
    assert not automatic_message({'headers': {'Auto-Submitted': 'no', 'Precedence': 'list'}})
    assert automatic_kind(new_message_text('Away until Monday.\n> Alex has left the company.')) == 'out_of_office'


@pytest.mark.asyncio
async def test_deterministic_reply_never_calls_model_even_for_opted_out(state):
    from unittest.mock import AsyncMock
    pid = await _person(state, 'alex@acme.com', status='opted_out')
    handler = make_handler(state, FakeProvider())
    handler._classify_intent = AsyncMock(side_effect=AssertionError('no model needed'))
    handler._stop_colleagues = AsyncMock(side_effect=AssertionError('no company stop'))
    await handler._process_reply('alex@acme.com', 'Away for a while.', '',
                                 reply_meta={'headers': {'X-Autoreply': 'yes'}})
    assert (await state.get_prospect(pid)).status == 'opted_out'
    assert (await state.get_conversations_by_status('closed'))[0].automatic


@pytest.mark.asyncio
async def test_hold_expires_and_approved_followup_resumes(state, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from sellbird.automatic_replies import followup_hold_until, followups_held
    import sellbird.agents.sender as sender_module
    pid = await _person(state, 'alex@acme.com')
    queued = await _queued(state, pid, 'alex@acme.com')
    now = datetime.now(timezone.utc)
    hold = followup_hold_until('I am away.', now=now)
    assert datetime.fromisoformat(hold) == (now + timedelta(days=7)).replace(tzinfo=None)
    await state.record_automatic_reply(pid, 'Away', 'out_of_office', hold)
    provider = FakeProvider()
    sender = make_sender(state, provider)
    await sender._drain_due()
    assert provider.sent == []
    assert (await state.get_outbox_item(queued))['status'] == 'approved'
    monkeypatch.setattr(sender_module, 'followups_held',
                        lambda p: followups_held(p, now=now + timedelta(days=8)))
    # The hold is the first blocker before normal checks; the approved test
    # item below supplies valid content to exercise sending after it expires.
    await state.update_outbox_item(queued, subject='A question', body='Would a short call work?',
                                   approved_by='you')
    await sender._drain_due()
    assert len(provider.sent) == 1
    assert (await state.get_outbox_item(queued))['status'] == 'sent'


@pytest.mark.parametrize('text,expected', [
    ('Back on 2026-12-20', '2026-12-21T00:00:00'),
    ('Returning January 5', '2027-01-06T00:00:00'),
    ('Away until 20 December 2026', '2026-12-21T00:00:00'),
    ('Back on 12/20/2026', '2026-12-21T00:00:00'),
    ('Back on Monday', '2026-12-15T00:00:00'),
])
def test_return_date_formats(text, expected):
    from datetime import datetime, timezone
    from sellbird.automatic_replies import followup_hold_until
    assert followup_hold_until(text, now=datetime(2026, 12, 11, tzinfo=timezone.utc)) == expected


def test_return_date_uses_recipient_zone():
    from datetime import datetime, timezone
    from sellbird.automatic_replies import followup_hold_until
    assert followup_hold_until('Back December 20, 2026', zone='America/New_York',
                               now=datetime(2026, 12, 11, tzinfo=timezone.utc)) == '2026-12-21T05:00:00'


@pytest.mark.asyncio
async def test_migration_24_preserves_existing_rows_and_is_repeatable(tmp_path, monkeypatch):
    import sqlite3
    import sellbird.state as state_module
    path = str(tmp_path / 'upgrade.db')
    manager = state_module.StateManager(path)
    migrations = state_module.MIGRATIONS
    monkeypatch.setattr(state_module, 'MIGRATIONS', migrations[:-1])
    await manager.init_db()
    pid = await manager.add_prospect(state_module.Prospect(email='alex@example.com', status='contacted'))
    monkeypatch.setattr(state_module, 'MIGRATIONS', migrations)
    await manager.init_db()
    await manager.init_db()
    person = await manager.get_prospect(pid)
    assert person.status == 'contacted' and person.contact_action == ''
    with sqlite3.connect(path) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0] == 24


@pytest.mark.asyncio
async def test_invalid_automatic_state_cannot_write(state):
    pid = await _person(state, 'alex@example.com')
    with pytest.raises(ValueError):
        await state.record_automatic_reply(pid, 'away', 'unknown')
    with pytest.raises(ValueError):
        await state.record_automatic_reply(pid, 'away', 'out_of_office', 'not a date')
    assert not (await state.get_prospect(pid)).auto_reply_kind
    assert await state.get_conversations_by_status('closed') == []


@pytest.mark.parametrize('text', [
    'I am away through December 15 and will return on December 18, 2026.',
    'I will return on\nDecember 18, 2026.',
])
def test_explicit_return_date_wins_over_departure_and_line_wrap(text):
    from datetime import datetime, timezone
    from sellbird.automatic_replies import followup_hold_until
    assert followup_hold_until(text, now=datetime(2026, 12, 11, tzinfo=timezone.utc)) == '2026-12-19T00:00:00'


@pytest.mark.asyncio
async def test_native_staging_keeps_temporarily_held_followups(state):
    from tests.test_outbox_native import seed_campaign
    pid = await _person(state, 'alex@acme.com', status='new')
    await state.record_automatic_reply(pid, 'Away', 'out_of_office', '2099-12-21T00:00:00')
    campaign = await seed_campaign(state, [pid])
    sender = make_sender(state, FakeProvider())
    await sender._stage_campaign_native(campaign)
    rows = await state.get_outbox()
    assert [r['step'] for r in rows] == [1, 2]
    assert all(r['status'] == 'pending_review' for r in rows)


@pytest.mark.asyncio
async def test_first_human_reply_sets_the_reply_date_and_preserves_auto_history(state):
    from datetime import datetime, timezone
    pid = await _person(state, 'alex@example.com')
    cid = await state.record_automatic_reply(pid, 'Away', 'out_of_office', '2099-12-21T00:00:00')
    await state.update_conversation(cid, created_at='2020-01-01T00:00:00')
    original = (await state.get_conversation(cid)).thread[0]
    before = datetime.now(timezone.utc).replace(tzinfo=None)
    handler = make_handler(state, FakeProvider(), intent='question')
    await handler._process_reply('alex@example.com', 'How does it work?', '')
    convo = await state.get_conversation(cid)
    assert convo.created_at >= before
    assert not convo.automatic
    assert convo.thread[0] == original and convo.thread[0].automatic

@pytest.mark.parametrize('text,expected', [
    ('I have left the office for the holidays and will return on January 5.', '2027-01-06T00:00:00'),
    ('I am out of the office until December 28. For urgent matters please contact our office at 555-0100.', '2026-12-29T00:00:00'),
    ("I'm away until January 15, 2027 and will get back to you when I return.", '2027-01-16T00:00:00'),
    ('out of the office until January 20 ... I will get back to you', '2027-01-21T00:00:00'),
])
def test_temporary_absence_keeps_temporary_hold(text, expected):
    from datetime import datetime, timezone
    from sellbird.automatic_replies import automatic_kind, followup_hold_until
    assert automatic_kind(text) == 'out_of_office'
    assert followup_hold_until(text, now=datetime(2026, 12, 11, tzinfo=timezone.utc)) == expected

@pytest.mark.asyncio
async def test_human_from_prefix_reaches_model_intact(state):
    from unittest.mock import AsyncMock
    pid = await _person(state, 'alex@acme.com')
    handler = make_handler(state, FakeProvider(), intent='question')
    handler._classify_intent = AsyncMock(return_value='question')
    text = 'From: a marketing standpoint this is interesting'
    await handler._process_reply('alex@acme.com', text, '', reply_meta={'subject': 'Re: hello'})
    assert handler._classify_intent.await_count == 1
    assert handler._classify_intent.await_args.args[0] == text
    assert (await state.get_prospect(pid)).status == 'replied'


from datetime import datetime, timezone
from sellbird.automatic_replies import followup_hold_until, automatic_kind

async def _run(state, text, subject='Re: hello', headers=None, intent='ooo', email='alex@acme.com'):
    provider = FakeProvider()
    provider.inbound = [InboundMessage(provider_id=f'p-{abs(hash(text))}', from_email=email,
                                       body=text, subject=subject, headers=headers or {})]
    await make_handler(state, provider, intent=intent)._run_native()


@pytest.mark.asyncio
@pytest.mark.parametrize('headers,subject', [
    ({'Precedence': 'bulk'}, 'Re: hello'),
    ({'Auto-Submitted': 'auto-replied'}, 'Re: hello'),
    ({}, 'Automatic reply: hello'),
])
async def test_P1_opt_out_text_with_auto_evidence_is_still_honoured(state, headers, subject):
    pid = await _person(state, 'alex@acme.com')
    q = await _queued(state, pid, 'alex@acme.com')
    await _run(state, 'Please remove me from your list. Unsubscribe.', subject, headers)
    p = await state.get_prospect(pid)
    print('P1', headers, subject, '->', p.status, p.auto_reply_kind, (await state.get_outbox_item(q))['status'])
    assert p.status == 'opted_out'
    assert (await state.get_outbox_item(q))['status'] == 'cancelled'


@pytest.mark.parametrize('text', [
    'I was out of the office until December 1 and am catching up on email.',
    'I will be away December 1 through December 5.',
])
def test_P4_past_no_year_date_does_not_hold_for_a_year(text):
    now = datetime(2026, 12, 11, 12, tzinfo=timezone.utc)
    hold = followup_hold_until(text, now=now)
    print('P4', text, '->', hold)
    assert hold < '2027-02-01'


@pytest.mark.asyncio
async def test_P6_reply_to_human_after_flag_is_blocked_at_send(state):
    pid = await _person(state, 'alex@acme.com')
    await _run(state, 'Alex is no longer with the company.', 'Automatic reply: hello', {'Auto-Submitted': 'auto-replied'})
    await _run(state, 'Actually I am still here, tell me more.', intent='interested')
    [item] = [o for o in await state.get_outbox() if o['kind'] == 'reply']
    p = await state.get_prospect(pid)
    blocked = await make_sender(state, FakeProvider())._blocked(item, p, False)
    assert p.contact_action == ''
    assert p.followup_hold_until == ''
    assert p.auto_reply_kind == 'left_company'
    print('P6', blocked)
    assert blocked is None


def test_unmonitored_holiday_inbox_has_temporary_hold():
    text = 'Our team inbox is unmonitored over the holidays; I am back January 4.'
    assert automatic_kind(text) == 'out_of_office'
    assert followup_hold_until(text, now=datetime(2026, 12, 11, tzinfo=timezone.utc)) == '2027-01-05T00:00:00'


@pytest.mark.parametrize('text', [
    'This mailbox is unmonitored. Contact us through our website.',
    'This mailbox is not being monitored. Our office will get back to you.',
])
def test_unmonitored_contact_instructions_are_not_absence_cues(text):
    assert automatic_kind(text) == 'not_monitored'


@pytest.mark.asyncio
async def test_human_legal_threat_is_escalated(state):
    pid = await _person(state, 'alex@acme.com')
    await _run(state, 'My lawyer will take legal action.', intent='question')
    assert not (await state.get_prospect(pid)).auto_reply_kind
    assert any(c.intent == 'escalate' for c in await state.get_conversations_by_status('needs_human'))


@pytest.mark.asyncio
@pytest.mark.parametrize('footer', ['Attorney at Law', 'GDPR notice', 'Lawyer'])
async def test_automatic_absence_with_legal_footer_preserves_sequence(state, footer):
    pid = await _person(state, 'alex@acme.com')
    q = await _queued(state, pid, 'alex@acme.com')
    before = await state.person_record(pid)
    queue_before = await state.get_outbox_item(q)
    await _run(state, 'I am out of the office until January 5.\n\nAlex Doe\n' + footer,
               headers={'Auto-Submitted': 'auto-replied'})
    after = await state.get_prospect(pid)
    detail = await state.person_record(pid)
    assert after.status == "contacted"
    assert detail["person"]["stage"] == before["person"]["stage"]
    assert detail["stage_events"] == before["stage_events"]
    assert after.auto_reply_kind == 'out_of_office'
    assert await state.get_outbox_item(q) == queue_before


@pytest.mark.parametrize('text', [
    'This mailbox is not monitored. Our office is open 9 until 5, please call 555-0100.',
    'This inbox is not monitored. Please call us back on 555-0100.',
])
def test_unmonitored_hours_and_phone_numbers_do_not_imply_return(text):
    assert automatic_kind(text) == 'not_monitored'


@pytest.mark.parametrize('text', [
    'This inbox is not monitored. Our office is open Monday through Friday, 9am to 5pm. Please call 555-0100.',
    'Please contact our office. We are open Monday through Friday.',
    'This inbox is unmonitored. Our office is open Mon-Fri.',
    'This inbox is not monitored until next week. Please call our office.',
])
def test_unmonitored_weekday_hours_do_not_imply_return(text):
    assert automatic_kind(text) == 'not_monitored'


@pytest.mark.parametrize('text', [
    "I'm on vacation and back Monday. Please contact our office for urgent matters.",
    'Please contact our office. I return on Monday, December 14.',
    'I am on holiday and this inbox is unmonitored. I will be back on Monday.',
    'This inbox is unmonitored until Monday.',
])
def test_unmonitored_weekday_return_stays_temporary(text):
    assert automatic_kind(text) == 'out_of_office'


@pytest.mark.parametrize('span', ['Monday through Friday', 'Monday to Friday', 'Mon-Fri', 'Mon–Fri'])
def test_unmonitored_callback_weekday_range_stays_blocked(span):
    assert automatic_kind(f'This inbox is unmonitored. Please call us back {span}.') == 'not_monitored'
