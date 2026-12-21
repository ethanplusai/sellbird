"""Phone numbers from a company's own site, and key people's numbers from Hunter.

Every business, person and number here is invented.
"""

import pytest
import pytest_asyncio

import sellbird.key_people as kp
from sellbird.collectors.phones import find_phones, kind_of, normalise, numbers_on_page
from sellbird.export import collect_prospects
from sellbird.models.company import Company
from sellbird.models.prospect import Prospect
from sellbird.state import StateManager

DANA = {"first_name": "Dana", "last_name": "Example", "full_name": "Dana Example"}
OMAR = {"first_name": "Omar", "last_name": "Sample", "full_name": "Omar Sample"}

HOME = """<header><a href="tel:+97143330000">Call us</a>
<a class="float" href="https://wa.me/971500000001">WhatsApp</a></header>
<div class="team">
 <div class="card"><h3>Dana Example</h3><p>Founder &amp; CEO</p><p>Mobile: 050 000 0002</p></div>
 <div class="card"><h3>Omar Sample</h3><p>Head of Sales</p>
   <a href="tel:+971 55 000 0003">+971 55 000 0003</a></div>
</div>
<footer>Invoice 0123456789 from 2024</footer>"""
ABOUT = """<p>Office: <a href="tel:+97143330000">04 333 0000</a></p>
<a href="https://api.whatsapp.com/send?phone=971500000001&amp;text=hi">Chat</a>"""


# ── reading numbers ──

@pytest.mark.parametrize("number, kind", [
    ("+971500000001", "mobile"), ("+97143330000", "office"), ("+966500000000", "mobile"),
    ("+97440000000", "office"), ("+97433000000", "mobile"), ("+447700900000", "mobile"),
    ("+13035550119", "phone"),
])
def test_kind_by_numbering_plan(number, kind):
    assert kind_of(number) == kind


def test_local_numbers_need_the_business_country():
    assert normalise("050 000 0002", "AE") == "+971500000002"
    assert normalise("050 000 0002", "") == ""
    assert normalise("+971 50 000 0002") == "+971500000002"
    assert normalise("00971500000002") == "+971500000002"


def test_whatsapp_link_is_read_as_whatsapp():
    recs = numbers_on_page('<a href="https://wa.me/971500000001?text=hi">Chat</a>', "https://x.test/")
    assert [(r["number"], r["kind"]) for r in recs] == [("+971500000001", "whatsapp")]


def test_bare_local_number_needs_a_cue_word():
    assert numbers_on_page("<p>Invoice 0500000002</p>", country="AE") == []
    recs = numbers_on_page("<p>Tel: 050 000 0002</p>", country="AE")
    assert [r["number"] for r in recs] == ["+971500000002"]


def test_numbers_go_to_the_person_named_next_to_them():
    found = find_phones([("https://x.test/", HOME), ("https://x.test/about", ABOUT)], [DANA, OMAR], "AE")
    people = found["people"]
    assert people[("dana", "example")]["number"] == "+971500000002"
    assert people[("dana", "example")]["kind"] == "mobile"
    assert people[("omar", "sample")]["number"] == "+971550000003"
    company = {r["number"]: r["kind"] for r in found["company"]}
    # On two pages: the business's own lines, nobody's personal number.
    assert company == {"+97143330000": "office", "+971500000001": "whatsapp"}
    assert found["company"][0]["kind"] == "office"
    assert "+971500000000" not in company


def test_a_number_two_people_share_is_nobodys():
    html = ("<div><h3>Dana Example</h3><p>Tel: +971 4 333 0009</p></div>"
            "<div><h3>Omar Sample</h3><p>Tel: +971 4 333 0009</p></div>")
    found = find_phones([("https://x.test/team", html)], [DANA, OMAR], "AE")
    assert found["people"] == {}
    assert [r["number"] for r in found["company"]] == ["+97143330009"]


def test_two_names_on_one_line_claim_nothing():
    html = "<p>Dana Example and Omar Sample, call +971 50 000 0004</p>"
    found = find_phones([("https://x.test/", html)], [DANA, OMAR], "AE")
    assert found["people"] == {}


# ── storing and key people ──

@pytest_asyncio.fixture
async def state(tmp_path):
    s = StateManager(str(tmp_path / "phones.db"))
    await s.init_db()
    return s


async def _person(state, **kw):
    cid = await state.add_company(Company(name="Example Agency", domain="example.com", location="Dubai, UAE"))
    base = dict(first_name="Dana", last_name="Example", title="Founder", email="dana@example.com",
                email_status="verified", company="Example Agency", company_id=cid)
    pid = await state.add_prospect(Prospect(**{**base, **kw}))
    return cid, pid


@pytest.mark.asyncio
async def test_numbers_are_saved_once_and_upgraded(state):
    cid, _ = await _person(state)
    rec = {"number": "+971500000001", "kind": "mobile", "person": "", "evidence": "", "url": ""}
    assert await state.save_phone_numbers(cid, [rec]) == 1
    assert await state.save_phone_numbers(cid, [dict(rec, kind="whatsapp", person="Dana Example")]) == 0
    rows = await state.get_phone_numbers(cid)
    assert [(r["kind"], r["person"]) for r in rows] == [("whatsapp", "Dana Example")]
    assert await state.set_company_phone(cid, "+97143330000")
    assert not await state.set_company_phone(cid, "+97143330001")


@pytest.mark.asyncio
async def test_a_persons_number_is_never_overwritten_by_a_less_personal_one(state):
    _, pid = await _person(state)
    assert await state.set_person_phone(pid, "+97143330000", "office", "website")
    assert not await state.set_person_phone(pid, "+97143330001", "office", "website",
                                            replace_less_personal=True)
    assert await state.set_person_phone(pid, "+971500000002", "mobile", "hunter",
                                        replace_less_personal=True)
    assert not await state.set_person_phone(pid, "+971500000009", "mobile", "hunter",
                                            replace_less_personal=True)
    p = await state.get_prospect(pid)
    assert (p.phone, p.phone_kind, p.phone_source) == ("+971500000002", "mobile", "hunter")


@pytest.mark.asyncio
async def test_warm_people_are_tagged_and_cold_ones_are_not(state):
    _, warm = await _person(state)
    _, cold = await _person(state, first_name="Omar", last_name="Sample", email="omar@example.com")
    _, lost = await _person(state, first_name="Lee", last_name="Test", email="lee@example.com")
    await state.update_prospect_status(warm, "interested")
    await state.update_prospect_status(lost, "lost")
    assert await kp.tag_warm_people(state) == [warm]
    assert await kp.tag_warm_people(state) == []
    p = await state.get_prospect(warm)
    assert p.key_person and p.key_person_reason == "replied with interest"
    assert not (await state.get_prospect(cold)).key_person


@pytest.mark.asyncio
async def test_hunter_is_asked_only_about_key_people_without_a_mobile(state, monkeypatch):
    monkeypatch.setenv("HUNTER_API_KEY", "test-key")
    asked = []

    async def fake_hunter(domain, first, last, key):
        asked.append((domain, first, last))
        return "050 000 0005"

    monkeypatch.setattr(kp, "hunter_phone", fake_hunter)
    _, pid = await _person(state)
    out = await kp.lookup_key_people(state)
    assert out["asked"] == 0 and asked == []          # not a key person yet

    await state.mark_key_person(pid, kp.MARKED_BY_YOU)

    async def country_for(company_id):
        return await kp.company_country(state, company_id)

    out = await kp.lookup_key_people(state, country_for=country_for)
    assert asked == [("example.com", "Dana", "Example")] and out["found"] == 1
    p = await state.get_prospect(pid)
    assert (p.phone, p.phone_kind, p.phone_source) == ("+971500000005", "mobile", "hunter")
    # Asked once: never again, whatever the answer was.
    out = await kp.lookup_key_people(state)
    assert out["asked"] == 0 and len(asked) == 1


@pytest.mark.asyncio
async def test_hunter_budget_and_outage_stop_lookups(state, monkeypatch):
    import sellbird.integrations.email_finder as ef

    monkeypatch.setenv("HUNTER_API_KEY", "test-key")
    _, pid = await _person(state)
    await state.mark_key_person(pid, kp.MARKED_BY_YOU)

    async def down(*a):
        raise ef.HunterUnavailable("timed out")

    monkeypatch.setattr(kp, "hunter_phone", down)
    out = await kp.lookup_key_people(state)
    assert out["asked"] == 0 and "reached" in out["reason"]
    # Backs off instead of waiting on a dead network every cycle.
    out = await kp.lookup_key_people(state)
    assert "later" in out["reason"]
    assert (await state.key_people_needing_hunter())[0]["id"] == pid

    await state.set_setting(kp._UNREACHABLE_KEY, "")
    monkeypatch.setenv("HUNTER_MONTHLY_SEARCHES", "0")
    out = await kp.lookup_key_people(state)
    assert "budget" in out["reason"]


@pytest.mark.asyncio
async def test_export_carries_the_number_and_the_tag(state):
    _, pid = await _person(state, phone="+971500000002", phone_kind="whatsapp", phone_source="website")
    await state.mark_key_person(pid, kp.MARKED_BY_YOU)
    rows = await collect_prospects(state, config=None)
    assert rows[0]["phone"] == "+971500000002"
    assert rows[0]["phone_kind"] == "whatsapp" and rows[0]["key_person"] == "yes"
