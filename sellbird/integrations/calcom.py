"""Read accepted Cal.com meetings before the native sender runs."""

from datetime import datetime, timedelta, timezone

import httpx


async def sync_bookings(state, event_type: int, key: str, *, transport=None) -> int:
    if not key:
        raise ValueError("Missing Cal.com key")
    since = datetime.now(timezone.utc) - timedelta(days=30)
    params = {"eventTypeId": event_type, "afterStart": since.isoformat(), "take": 100}
    headers = {"Authorization": f"Bearer {key}", "cal-api-version": "2026-05-01"}
    recorded = 0
    async with httpx.AsyncClient(headers=headers, timeout=12, transport=transport) as client:
        for _ in range(20):
            response = await client.get("https://api.cal.com/v2/bookings", params=params)
            response.raise_for_status()
            page = response.json()
            if page["status"] != "success" or not isinstance(page["data"], list):
                raise ValueError("Unexpected Cal.com response")
            for booking in page["data"]:
                if booking["eventTypeId"] != event_type or booking["status"] != "accepted":
                    continue
                start = datetime.fromisoformat(booking["start"].replace("Z", "+00:00"))
                if start < since:
                    continue
                attendees = booking["attendees"]
                if not attendees or not attendees[0].get("email"):
                    raise ValueError("Booking lacks an attendee address")
                for attendee in attendees:
                    person = await state.get_prospect_by_email(attendee["email"])
                    if not person or person.status == "opted_out":
                        continue
                    marker = f"calcom:{event_type}:{booking['uid']}:{person.id}"
                    if await state.get_setting(marker):
                        continue
                    if person.status != "meeting":
                        result = await state.record_booking(
                            person.id, starts_at=start.isoformat(), note="Confirmed on Cal.com", by="sellbird")
                        recorded += int(bool(result))
                    await state.set_setting(marker, "1")
            pagination = page["pagination"]
            if pagination["hasMore"] is False:
                return recorded
            cursor = pagination["nextCursor"]
            if not cursor or cursor == params.get("cursor"):
                raise ValueError("Invalid Cal.com page cursor")
            params["cursor"] = cursor
    raise ValueError("Cal.com page limit exceeded")
