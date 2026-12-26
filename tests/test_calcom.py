from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from sellbird.integrations import calcom
from tests.test_outbox_native import FakeProvider, make_handler, seed_prospect, state


@pytest.mark.asyncio
async def test_confirmed_demo_stops_followups_once(state):
    pid = await seed_prospect(state, status="contacted")
    other = await seed_prospect(state, email="other@college.example", status="contacted")
    queued = await state.add_outbox_item(
        prospect_id=pid, to_email="jane@acme.com", subject="Test", body="Test", status="approved",
        step=2, campaign_id="test", send_at="2026-01-01T00:00:00")
    booking = dict(uid="abc", eventTypeId=123, status="accepted", start=datetime.now(timezone.utc).isoformat(),
                   attendees=[{"email": "JANE@acme.com"}])
    unrelated = dict(booking, attendees=[{"email": "other@college.example"}])

    def respond(request):
        assert request.method == "GET" and request.url.host == "api.cal.com"
        assert request.url.params["eventTypeId"] == "123"
        assert request.headers["Authorization"] == "Bearer test-only"
        if "cursor" not in request.url.params:
            rows = [dict(unrelated, status="cancelled"), dict(unrelated, status="pending"),
                    dict(unrelated, eventTypeId=999)]
            return httpx.Response(200, json=dict(status="success", data=rows,
                                                 pagination=dict(hasMore=True, nextCursor="page-2")))
        assert request.url.params["cursor"] == "page-2"
        return httpx.Response(200, json=dict(status="success", data=[booking], pagination=dict(hasMore=False)))

    transport = httpx.MockTransport(respond)
    assert await calcom.sync_bookings(state, 123, "test-only", transport=transport) == 1
    assert await calcom.sync_bookings(state, 123, "test-only", transport=transport) == 0
    assert (await state.get_outbox_item(queued))["status"] == "cancelled"
    assert (await state.get_prospect(pid)).status == "meeting"
    assert (await state.get_prospect(other)).status == "contacted"
    assert len(await state.get_meetings()) == 1


@pytest.mark.asyncio
async def test_calendar_failure_holds_the_send_phase(state, monkeypatch):
    handler = make_handler(state, FakeProvider())
    handler.env.calcom_api_key = "test-only"
    monkeypatch.setattr(handler.config.product, "offer", SimpleNamespace(cal_event_type_id=123), raising=False)
    check = AsyncMock(side_effect=TimeoutError())
    monkeypatch.setattr(calcom, "sync_bookings", check)
    assert await handler.run() is False
    check.assert_awaited_once_with(state, 123, "test-only")
    assert "Cal.com" in handler.last_read_problem
