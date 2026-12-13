"""Automatic replies remain visible without inflating human reply counts."""
import asyncio

from tests.test_dashboard_manual_send import env, client
from sellbird.state import StateManager, Prospect


def test_automatic_message_is_visible_closed_with_action_flag(client, env):
    state = StateManager(str(env['db']))
    pid = asyncio.run(state.add_prospect(Prospect(email='alex@acme.com', status='contacted')))
    asyncio.run(state.record_automatic_reply(pid, 'Mailbox not monitored.', 'not_monitored'))
    [convo] = client.get('/api/conversations').json()
    assert convo['automatic'] == 1 and convo['kind'] == 'not_monitored'
    assert convo['status'] == 'closed'
    person = client.get('/api/prospects/' + pid).json()['person']
    assert person['contact_action'] == 'find_another_address'
    assert person['email_status'] == 'not_monitored'
    assert client.get('/api/today').json()['stats']['needs_human'] == 0
    assert sum(client.get('/api/trend').json()['replies']) == 0
    numbers = client.get('/api/numbers').json()
    assert numbers['funnel'][2]['n'] == 0
    assert client.get('/api/stat/replies').json()['items'] == []
