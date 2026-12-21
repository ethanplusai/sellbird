"""Key people: the ones most likely to become clients, and their numbers.

Someone becomes a key person when they reply with interest, say yes to the
offer, book a meeting or reach a proposal, or when you mark them yourself
(``sellbird phones --key ID``). Sellbird then asks Hunter's Email Finder for
that person's phone number, one lookup per cycle at most, drawing on the
same monthly Hunter budget as the other Hunter lookups
(HUNTER_MONTHLY_SEARCHES). Nobody else gets a paid lookup: everyone's
numbers otherwise come free from their company's own site.

A number is only ever stored. Sellbird never calls or texts anyone from
here; texting still needs that person's recorded yes (sellbird.consent).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import httpx

from sellbird.collectors import phones as phones_mod
from sellbird.integrations import email_finder as ef

logger = logging.getLogger("sellbird.key_people")

# Warm, by stage, by prospect status, or by the intent of a reply.
WARM_STAGES = {"meeting_booked": "booked a meeting", "proposal": "has a proposal"}
WARM_STATUSES = {"accepted_offer": "said yes to your offer", "interested": "replied with interest",
                 "meeting": "booked a meeting"}
WARM_INTENTS = {"accepted_offer": "said yes to your offer", "interested": "replied with interest"}
MARKED_BY_YOU = "marked by you"

HUNTER_LOOKUPS_PER_CYCLE = 1
# After Hunter can't be reached, wait this long before trying again, so a
# blocked network doesn't hold every cycle up for the full timeout.
HUNTER_RETRY_AFTER = timedelta(hours=6)
_UNREACHABLE_KEY = "hunter_phone_unreachable_until"


def warm_reason(row: dict) -> str:
    """Why this person is likely to buy, or '' when they aren't (yet)."""
    for value, table in ((row.get("stage"), WARM_STAGES), (row.get("status"), WARM_STATUSES),
                         (row.get("intent"), WARM_INTENTS)):
        if value in table:
            return table[value]
    return ""


async def tag_warm_people(state) -> list[str]:
    """Tag everyone who has just become warm. Returns their ids."""
    tagged = []
    rows = await state.key_person_candidates(WARM_STAGES, WARM_STATUSES, WARM_INTENTS)
    for row in rows:
        reason = warm_reason(row)
        if reason and await state.mark_key_person(row["id"], reason):
            tagged.append(row["id"])
            logger.info(f"Key person tagged ({reason}): {row['id']}")
    return tagged


async def hunter_phone(domain: str, first_name: str, last_name: str, api_key: str) -> str:
    """The phone number Hunter's Email Finder has for this person ('' when
    it has none). Raises HunterUnavailable when Hunter couldn't answer."""
    params = {"domain": domain, "first_name": first_name, "last_name": last_name}
    resp = None
    # Some networks advertise IPv6 but never complete a connection over it:
    # a connection that can't be made is tried once more over IPv4.
    for transport in (None, "ipv4"):
        kwargs = {"transport": httpx.AsyncHTTPTransport(local_address="0.0.0.0")} if transport else {}
        try:
            async with httpx.AsyncClient(timeout=ef.API_TIMEOUT, **kwargs) as client:
                resp = await client.get("https://api.hunter.io/v2/email-finder",
                                        params=params, headers=ef._hunter_headers(api_key))
            break
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            if transport:
                raise ef.HunterUnavailable(ef._redact(e, api_key)) from e
        except httpx.HTTPError as e:
            raise ef.HunterUnavailable(ef._redact(e, api_key)) from e
    if resp.status_code == 429 or resp.status_code >= 500:
        raise ef.HunterUnavailable(f"HTTP {resp.status_code}")
    if resp.status_code != 200:
        return ""
    try:
        data = (resp.json() or {}).get("data") or {}
    except ValueError:
        raise ef.HunterUnavailable("bad JSON")
    return str(data.get("phone_number") or "").strip()


async def _hunter_waiting(state) -> bool:
    try:
        until = await state.get_setting(_UNREACHABLE_KEY, "")
    except Exception:
        return False
    if not until:
        return False
    try:
        return datetime.fromisoformat(until) > datetime.now(timezone.utc)
    except ValueError:
        return False


async def lookup_key_people(state, *, limit: int = HUNTER_LOOKUPS_PER_CYCLE,
                            country_for=None) -> dict:
    """Ask Hunter for the numbers of key people who have no mobile yet.

    ``country_for(company_id)`` gives a company's country, for numbers
    Hunter returns without a country code. Returns counts:
    {"asked", "found", "skipped"} and "reason" when nothing was asked.
    """
    out = {"asked": 0, "found": 0, "skipped": 0, "reason": ""}
    api_key = ef._hunter_api_key()
    if not api_key:
        out["reason"] = "no HUNTER_API_KEY in .env"
        return out
    if await _hunter_waiting(state):
        out["reason"] = "Hunter couldn't be reached recently; trying again later"
        return out
    people = await state.key_people_needing_hunter(limit=limit)
    for person in people:
        domain = person.get("domain") or (person.get("email") or "").rpartition("@")[2]
        if not domain:
            await state.mark_hunter_phone_checked(person["id"])
            out["skipped"] += 1
            continue
        if await ef.hunter_searches_remaining(state) <= 0:
            out["reason"] = "this month's Hunter budget is spent"
            break
        await ef.record_hunter_search(state)
        try:
            raw = await hunter_phone(domain, person["first_name"], person["last_name"], api_key)
        except ef.HunterUnavailable as e:
            logger.info(f"Hunter phone lookup unavailable: {e}")
            until = datetime.now(timezone.utc) + HUNTER_RETRY_AFTER
            try:
                await state.set_setting(_UNREACHABLE_KEY, until.isoformat())
            except Exception:
                pass
            out["reason"] = "Hunter couldn't be reached"
            break
        out["asked"] += 1
        await state.mark_hunter_phone_checked(person["id"])
        if not raw:
            continue
        country = ""
        if country_for is not None:
            try:
                country = await country_for(person.get("company_id", ""))
            except Exception:
                country = ""
        number = phones_mod.normalise(raw, country)
        if not number:
            continue
        kind = phones_mod.kind_of(number)
        name = f"{person['first_name']} {person['last_name']}".strip()
        await state.save_phone_numbers(person.get("company_id", ""), [{
            "number": number, "kind": kind, "person": name,
            "evidence": "Hunter Email Finder", "url": ""}], source="hunter")
        if await state.set_person_phone(person["id"], number, kind, "hunter", replace_less_personal=True):
            out["found"] += 1
            logger.info(f"Hunter found a {kind} number for key person {person['id']}")
    return out


async def company_country(state, company_id: str) -> str:
    """The country a company's location names ('' when it doesn't)."""
    from sellbird.send_window import country_for
    if not company_id:
        return ""
    company = await state.get_company(company_id)
    if not company or not company.location:
        return ""
    country, _ = country_for(company.location)
    return country


async def run(state) -> dict:
    """One cycle: tag anyone newly warm, then look up a key person's number."""
    tagged = await tag_warm_people(state)

    async def country_for(company_id):
        return await company_country(state, company_id)

    result = await lookup_key_people(state, country_for=country_for)
    result["tagged"] = len(tagged)
    return result
