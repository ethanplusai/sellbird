"""How to reach a business: phones, WhatsApp, published emails, Instagram."""

from types import SimpleNamespace

import pytest

from sellbird.collectors import discover as D
from sellbird.collectors.profile import ProfileCollector
from sellbird.config import ICPConfig
from sellbird.contacts import extract_channels, phones_for
from sellbird.fit import company_fit
from sellbird.integrations import nimble
from sellbird.register import COLUMNS, build_register

# Invented business; nothing here belongs to a real company.
PAGE = """<html><body>
<a href="mailto:contacto@uno.example.com?subject=hola">Escribenos</a>
<a href="https://wa.me/573105551234?text=hola">WhatsApp</a>
<a href="https://www.instagram.com/uno_example/">IG</a>
<a href="https://www.instagram.com/p/abc123/">post</a>
<img src="logo@2x.png">
<footer>Tel: (601) 744 5566 · info@uno.example.com</footer></body></html>"""


def test_a_page_gives_its_ways_to_reach_the_business():
    ch = extract_channels(PAGE, "CO")
    assert ch.whatsapp == ["+573105551234"]
    assert ch.landlines == ["+576017445566"]
    assert ch.emails == ["contacto@uno.example.com", "info@uno.example.com"]
    assert ch.instagram == "https://www.instagram.com/uno_example/"
    assert ch.widget and ch.any()


def test_an_empty_or_unrelated_page_gives_nothing():
    assert not extract_channels("<html><body>hola</body></html>", "CO").any()
    assert not extract_channels("", "CO").any()


def test_a_mobile_tel_link_is_a_whatsapp_candidate_but_a_landline_is_not():
    ch = extract_channels('<a href="tel:+57 320 999 8877">x</a><a href="tel:6017445566">y</a>', "CO")
    assert ch.whatsapp == ["+573209998877"] and ch.landlines == ["+576017445566"]


def test_phones_for_prefers_the_listing_then_the_site():
    c = {"phone": "+573105551234"}
    assert phones_for(c, [], "CO") == ("+573105551234", "MOBILE", "+573105551234")
    land = {"phone": "(601) 744 5566"}
    assert phones_for(land, [], "CO") == ("+576017445566", "LANDLINE", "")
    obs = [{"signal_code": "WHATSAPP_NUMBER", "value_text": "+573001112233"}]
    assert phones_for(land, obs, "CO")[2] == "+573001112233"


# ---- fit: a phone is a way to reach them ----
CFG = SimpleNamespace(icp=SimpleNamespace(industries=["inmobiliaria"], titles=[]),
                      compliance=SimpleNamespace(do_not_contact=[]))


def test_a_mobile_number_is_not_no_way_to_reach():
    score, reasons = company_fit({"industry": "inmobiliaria", "phone": "310 555 1234"},
                                 [], [], CFG)
    assert "WhatsApp-capable mobile number" in reasons
    assert not any("no way" in r for r in reasons)
    empty = company_fit({"industry": "inmobiliaria"}, [], [], CFG)
    assert "no way to reach yet" in empty[1] and score > empty[0]


def test_form_only_keeps_its_old_wording():
    obs = [{"signal_code": "CONTACT_FORM_URL", "value_text": "u"}]
    assert "contact form only" in company_fit({"industry": "x"}, [], obs, CFG)[1]


# ---- register ----
@pytest.mark.asyncio
async def test_register_shows_phone_whatsapp_and_site_signals():
    company = {"id": "c1", "name": "Agencia Uno", "domain": "uno.example.com",
               "industry": "inmobiliaria", "location": "Bogotá", "phone": "310 555 1234",
               "created_at": "2026-12-10 10:00", "source": "discover:apify_maps",
               "profile_checked_at": "x"}
    obs = [
        {"company_id": "c1", "signal_code": "SITE_EMAIL", "value_text": "a@uno.example.com"},
        {"company_id": "c1", "signal_code": "INSTAGRAM_URL", "value_text": "https://www.instagram.com/u/"},
        {"company_id": "c1", "signal_code": "WHATSAPP_WIDGET", "value_num": 0},
    ]

    async def query_db(sql, params=()):
        if "FROM companies" in sql:
            return [company]
        if "FROM observations" in sql:
            return obs
        return []

    (row,) = await build_register(query_db, CFG)
    assert (row["phone"], row["phone_type"], row["whatsapp"]) == (
        "+573105551234", "MOBILE", "+573105551234")
    assert row["site_emails"] == "a@uno.example.com"
    assert row["instagram"].endswith("/u/") and row["whatsapp_button"] == "no"
    assert {"phone", "phone_type", "whatsapp", "site_emails", "instagram",
            "whatsapp_button"} <= set(COLUMNS)


# ---- profiling reads channels, with Nimbleway only when the plain pages give none ----
class Collector(ProfileCollector):
    def __init__(self, pages):
        super().__init__(state=None, confirmed={"WHATSAPP_NUMBER", "SITE_EMAIL", "WHATSAPP_WIDGET"})
        self.pages = pages

    async def _get(self, url):
        return self.pages.get(url, "")


async def collect(c, home):
    out = []

    def add(code, *, num=None, text="", conf=1.0, url=""):
        out.append((code, num, text))

    await c._channels("https://uno.example.com", home, add)
    return out


@pytest.mark.asyncio
async def test_the_homepage_is_enough(monkeypatch):
    called = []

    async def fake(url, **kw):
        called.append(url)
        return ""

    monkeypatch.setattr(nimble, "fallback_html", fake)
    monkeypatch.setenv("NIMBLE_API_KEY", "k")
    out = await collect(Collector({}), PAGE)
    assert ("WHATSAPP_NUMBER", None, "+573105551234") in out and not called


@pytest.mark.asyncio
async def test_the_contact_page_is_tried_next(monkeypatch):
    monkeypatch.delenv("NIMBLE_API_KEY", raising=False)
    page = PAGE + "x" * 600
    out = await collect(Collector({"https://uno.example.com/contacto": page}),
                        "<html><body>nada</body></html>")
    assert ("WHATSAPP_NUMBER", None, "+573105551234") in out


@pytest.mark.asyncio
async def test_nimbleway_renders_a_page_that_showed_nothing(monkeypatch):
    async def fake(url, **kw):
        return PAGE

    monkeypatch.setattr(nimble, "fallback_html", fake)
    monkeypatch.setenv("NIMBLE_API_KEY", "k")
    out = await collect(Collector({}), "<html><body><div id='root'></div></body></html>")
    assert ("WHATSAPP_NUMBER", None, "+573105551234") in out
    assert ("WHATSAPP_WIDGET", 1, "") in out


@pytest.mark.asyncio
async def test_without_nimbleway_a_bare_page_says_no_button(monkeypatch):
    monkeypatch.delenv("NIMBLE_API_KEY", raising=False)
    out = await collect(Collector({}), "<html><body>nada</body></html>")
    assert out == [("WHATSAPP_WIDGET", 0, "")]


# ---- who is not the customer ----
@pytest.mark.parametrize("domain", [
    "fincaraiz.com.co", "www.metrocuadrado.com", "ciencuadras.com", "properati.com.co"])
def test_property_portals_are_junk(domain):
    assert D.is_junk(domain)


def test_icp_can_exclude_chains_by_domain_or_name():
    icp = ICPConfig(industries=["x"], company_size="s", titles=[], geography=[],
                    exclude_domains=["remax.example"], exclude_names=["Franquicia Ejemplo"])
    assert D.excluded_by_icp("co.remax.example", "Oficina", icp)
    assert D.excluded_by_icp("otra.example.com", "Oficina Franquicia Ejemplo Norte", icp)
    assert not D.excluded_by_icp("pyme.example.com", "Agencia Pyme", icp)
