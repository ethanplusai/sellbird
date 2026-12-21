"""Tests for the pattern-first email pipeline."""

import os
import tempfile

import pytest
import pytest_asyncio

from sellbird.state import StateManager
from sellbird.integrations import email_finder as ef
from sellbird.integrations.email_finder import (
    EmailResult,
    build_email,
    classify_mx,
    derive_pattern,
    find_email,
    generate_patterns,
    infer_pattern_from_email,
    _status_from_verdict,
    _translate_hunter_pattern,
)


@pytest_asyncio.fixture
async def state():
    with tempfile.TemporaryDirectory() as tmpdir:
        sm = StateManager(os.path.join(tmpdir, "test.db"))
        await sm.init_db()
        yield sm


class Env:
    def __init__(self, **kw):
        self.reoon_api_key = kw.get("reoon", "")
        self.zerobounce_api_key = kw.get("zerobounce", "")


# ── pattern building / inference ──


def test_build_email_patterns():
    assert build_email("{f}.{l}", "Jane", "Doe", "acme.com") == "jane.doe@acme.com"
    assert build_email("{fi}{l}", "Jane", "Doe", "acme.com") == "jdoe@acme.com"
    assert build_email("{f}", "Jane", "Doe", "acme.com") == "jane@acme.com"
    assert build_email("{f}.{l}", "", "Doe", "acme.com") == ""
    assert build_email("nonexistent", "Jane", "Doe", "acme.com") == ""


def test_generate_patterns_dedup_and_order():
    patterns = generate_patterns("Jane", "Doe", "acme.com")
    assert patterns[0] == "jane.doe@acme.com"   # most common first
    assert "jdoe@acme.com" in patterns
    assert len(patterns) == len(set(patterns))


def test_infer_pattern_from_email():
    assert infer_pattern_from_email("jane.doe@acme.com", "Jane", "Doe") == "{f}.{l}"
    assert infer_pattern_from_email("jdoe@acme.com", "Jane", "Doe") == "{fi}{l}"
    assert infer_pattern_from_email("janedoe@acme.com", "Jane", "Doe") == "{f}{l}"
    assert infer_pattern_from_email("random@acme.com", "Jane", "Doe") is None


def test_translate_hunter_pattern():
    assert _translate_hunter_pattern("{first}.{last}") == "{f}.{l}"
    assert _translate_hunter_pattern("{f}{last}") == "{fi}{l}"
    assert _translate_hunter_pattern("{unknown}") is None


# ── MX classification ──


def test_classify_mx():
    assert classify_mx("aspmx.l.google.com") == "google"
    assert classify_mx("acme-com.mail.protection.outlook.com") == "microsoft"
    assert classify_mx("mx.pphosted.com") == "gateway"
    assert classify_mx("mail.smallco.com") == "other"
    assert classify_mx("") == "none"


# ── verdict → status mapping ──


def test_status_from_verdict():
    assert _status_from_verdict({"status": "valid", "catch_all": False}) == "verified"
    assert _status_from_verdict({"status": "deliverable"}) == "verified"
    assert _status_from_verdict({"status": "invalid"}) == "invalid"
    # catch_all always wins, even over a "valid" status
    assert _status_from_verdict({"status": "valid", "catch_all": True}) == "risky"
    assert _status_from_verdict({"status": "unknown"}) is None


# ── pattern derivation with cache + known emails ──


@pytest.mark.asyncio
async def test_derive_pattern_from_known_email(state):
    pattern, source, conf = await derive_pattern(
        "acme.com",
        known_emails=[("john.smith@acme.com", "John", "Smith")],
        state=state,
    )
    assert pattern == "{f}.{l}"
    assert source == "known_email"
    assert conf >= 0.9


@pytest.mark.asyncio
async def test_derive_pattern_uses_cache(state):
    await state.save_email_pattern(
        "acme.com", pattern="{fi}{l}", source="scraped_mailto", confidence=0.85
    )
    pattern, source, conf = await derive_pattern("acme.com", state=state)
    assert pattern == "{fi}{l}"
    assert source == "scraped_mailto"


@pytest.mark.asyncio
async def test_derive_pattern_default_no_signal(state, monkeypatch):
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")
    pattern, source, conf = await derive_pattern("unknown-co.com", state=state)
    assert pattern == "{f}.{l}"
    assert source == "default"
    assert conf < 0.5


# ── find_email end-to-end (mocked network) ──


@pytest.mark.asyncio
async def test_find_email_no_mx_is_invalid(state, monkeypatch):
    async def no_mx(domain):
        return None
    monkeypatch.setattr(ef, "get_mx_host", no_mx)
    result = await find_email("Jane", "Doe", "acme.com", state=state)
    assert result.status == "invalid"
    assert result.mx_type == "none"


@pytest.mark.asyncio
async def test_find_email_verify_false_is_guess(state, monkeypatch):
    async def google_mx(domain):
        return "aspmx.l.google.com"
    monkeypatch.setattr(ef, "get_mx_host", google_mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")

    result = await find_email("Jane", "Doe", "acme.com", verify=False, state=state)
    assert result.status == "guess"
    assert result.email == "jane.doe@acme.com"
    assert result.mx_type == "google"
    # Pattern still cached even without verification
    cached = await state.get_email_pattern("acme.com")
    assert cached["mx_type"] == "google"


@pytest.mark.asyncio
async def test_find_email_verified_via_reoon(state, monkeypatch):
    async def google_mx(domain):
        return "aspmx.l.google.com"
    monkeypatch.setattr(ef, "get_mx_host", google_mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")

    async def fake_reoon(email, key):
        return {"status": "valid", "catch_all": False}
    monkeypatch.setattr(ef, "verify_reoon", fake_reoon)

    result = await find_email(
        "Jane", "Doe", "acme.com", env=Env(reoon="k"), state=state
    )
    assert result.status == "verified"
    assert result.verified and result.sendable


@pytest.mark.asyncio
async def test_find_email_catch_all_is_risky(state, monkeypatch):
    async def ms_mx(domain):
        return "acme.mail.protection.outlook.com"
    monkeypatch.setattr(ef, "get_mx_host", ms_mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")

    async def fake_zb(email, key):
        return {"status": "valid", "catch_all": True}
    monkeypatch.setattr(ef, "verify_zerobounce", fake_zb)

    result = await find_email(
        "Jane", "Doe", "acme.com", env=Env(zerobounce="k"), state=state
    )
    assert result.status == "risky"
    assert not result.sendable   # verified-only by default
    # catch-all flag persisted
    cached = await state.get_email_pattern("acme.com")
    assert cached["is_catch_all"] == 1


@pytest.mark.asyncio
async def test_find_email_invalid_from_provider(state, monkeypatch):
    async def google_mx(domain):
        return "aspmx.l.google.com"
    monkeypatch.setattr(ef, "get_mx_host", google_mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")

    async def fake_reoon(email, key):
        return {"status": "invalid", "catch_all": False}
    monkeypatch.setattr(ef, "verify_reoon", fake_reoon)

    result = await find_email(
        "Jane", "Doe", "acme.com", env=Env(reoon="k"), state=state
    )
    assert result.status == "invalid"


@pytest.mark.asyncio
async def test_find_email_inconclusive_is_guess_not_verified(state, monkeypatch):
    """The core bug fix: no verifier confirmation → 'guess', never 'verified'."""
    async def google_mx(domain):
        return "aspmx.l.google.com"
    monkeypatch.setattr(ef, "get_mx_host", google_mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")
    # No verifier keys configured at all → nothing can confirm.
    result = await find_email("Jane", "Doe", "acme.com", env=Env(), state=state)
    assert result.status == "guess"
    assert not result.verified


# ── shared Hunter domain-search budget ──


@pytest.mark.asyncio
async def test_hunter_budget_defaults_to_free_tier(state, monkeypatch):
    monkeypatch.delenv("HUNTER_MONTHLY_SEARCHES", raising=False)
    assert await ef.hunter_searches_remaining(state) == 25
    await ef.record_hunter_search(state)
    assert await ef.hunter_searches_remaining(state) == 24


@pytest.mark.asyncio
async def test_hunter_budget_follows_paid_plan_setting(state, monkeypatch):
    monkeypatch.setenv("HUNTER_MONTHLY_SEARCHES", "500")
    assert await ef.hunter_searches_remaining(state) == 500


@pytest.mark.asyncio
async def test_derive_pattern_spends_and_respects_hunter_budget(state, monkeypatch):
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "k")
    monkeypatch.setenv("HUNTER_MONTHLY_SEARCHES", "1")
    calls = []

    async def fake_hunter(domain, key):
        calls.append(domain)
        return "{f}.{l}", 0.8

    monkeypatch.setattr(ef, "_hunter_domain_pattern", fake_hunter)
    _, source, _ = await derive_pattern("first-co.com", state=state)
    assert source == "hunter_domain_search"
    _, source, _ = await derive_pattern("second-co.com", state=state)
    assert source == "default"
    assert calls == ["first-co.com"]


def test_a_blocked_port_25_is_given_up_after_three_silent_connects(monkeypatch):
    """At home or on a cloud host port 25 is usually blocked: every probe then
    waited 10 s for nothing. Three silent connects in a row stop probing for a while."""
    import asyncio
    import sellbird.integrations.email_finder as ef_mod
    tries = []

    class Silent:
        def __init__(self, hostname, port, timeout):
            tries.append(hostname)
        async def connect(self):
            raise asyncio.TimeoutError()
        async def quit(self):
            pass

    async def mx(domain):
        return "mx." + domain

    monkeypatch.setattr(ef_mod.aiosmtplib, "SMTP", Silent)
    monkeypatch.setattr(ef_mod, "get_mx_host", mx)
    monkeypatch.setattr(ef_mod, "_smtp_silent", 0)
    monkeypatch.setattr(ef_mod, "_smtp_off_until", 0.0)
    for i in range(5):
        assert asyncio.run(ef_mod.verify_email_smtp(f"a@d{i}.example")) is None
    assert len(tries) == 3


def test_accented_names_fold_to_their_letters_never_drop_them():
    """«Cristián» gave cristin@ and «López» lpez@: every Spanish name with an accent was a wrong address."""
    from sellbird.integrations.email_finder import build_email
    assert build_email("{f}.{l}", "Cristián", "McIntosh", "example.vc") == "cristian.mcintosh@example.vc"
    assert build_email("{f}.{l}", "David", "López", "example.com") == "david.lopez@example.com"
    assert build_email("{f}{l}", "Joaquín", "Muñoz", "example.es") == "joaquinmunoz@example.es"
    assert build_email("{f}.{l}", "Jürgen", "Groß", "example.de") == "jurgen.gross@example.de"


def test_a_verifier_out_of_credits_says_so(monkeypatch, caplog):
    """Reoon answered 403 «Not enough credits» and every address stayed a guess, silently."""
    import asyncio
    import logging
    import sellbird.integrations.email_finder as ef_mod

    class Resp:
        status_code = 403
        text = '{"reason":"Not enough credits available. Please recharge.","status":"error"}'
        def json(self):
            return {"reason": "Not enough credits available. Please recharge.", "status": "error"}

    class Client:
        def __init__(self, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def get(self, *a, **k): return Resp()

    monkeypatch.setattr(ef_mod.httpx, "AsyncClient", Client)
    with caplog.at_level(logging.WARNING, logger=ef_mod.logger.name):
        assert asyncio.run(ef_mod.verify_reoon("a@example.com", "k")) is None
    assert "Reoon refused (403): Not enough credits available. Please recharge." in caplog.text


def test_a_known_catch_all_domain_spends_no_credit(monkeypatch):
    """A catch-all domain accepts any address: a verifier can only answer «catch-all», so the credit is wasted."""
    import asyncio
    from types import SimpleNamespace
    import sellbird.integrations.email_finder as ef_mod

    async def mx(domain):
        return "mx.example.net"

    async def never(*a, **k):
        raise AssertionError("no verifier call on a known catch-all domain")

    class State:
        async def get_email_pattern(self, domain):
            return {"pattern": "{f}.{l}", "source": "known_email", "confidence": 0.9, "is_catch_all": 1}
        async def save_email_pattern(self, *a, **k):
            pass

    monkeypatch.setattr(ef_mod, "get_mx_host", mx)
    monkeypatch.setattr(ef_mod, "_verify_candidate", never)
    env = SimpleNamespace(reoon_api_key="k", zerobounce_api_key="")
    r = asyncio.run(ef_mod.find_email("Ana", "Ruiz", "example.vc", env=env, state=State()))
    assert (r.email, r.status) == ("ana.ruiz@example.vc", "risky")


@pytest.mark.asyncio
async def test_an_invalid_guess_tries_two_more_formats_and_remembers_the_right_one(state, monkeypatch):
    """first.last@ bounced for 9 of 15 investors: try the next likely formats, then reuse the one that works."""
    async def mx(domain):
        return "mx.example.net"
    monkeypatch.setattr(ef, "get_mx_host", mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")
    asked = []

    async def verify(email, mx_type, env):
        asked.append(email)
        return ("verified" if email.split("@")[0] in ("jane", "john") else "invalid"), False
    monkeypatch.setattr(ef, "_verify_candidate", verify)

    r = await find_email("Jane", "Doe", "example.vc", env=Env(reoon="k"), state=state)
    assert (r.email, r.status, r.pattern) == ("jane@example.vc", "verified", "{f}")
    assert asked == ["jane.doe@example.vc", "jane@example.vc"]

    asked.clear()
    r = await find_email("John", "Roe", "example.vc", env=Env(reoon="k"), state=state)
    assert (r.email, r.status) == ("john@example.vc", "verified") and asked == ["john@example.vc"]


@pytest.mark.asyncio
async def test_at_most_two_extra_formats_are_tried(state, monkeypatch):
    async def mx(domain):
        return "mx.example.net"
    monkeypatch.setattr(ef, "get_mx_host", mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")
    asked = []

    async def verify(email, mx_type, env):
        asked.append(email)
        return "invalid", False
    monkeypatch.setattr(ef, "_verify_candidate", verify)

    r = await find_email("Jane", "Doe", "example.vc", env=Env(reoon="k"), state=state)
    assert r.status == "invalid" and len(asked) == 3


@pytest.mark.asyncio
async def test_a_published_address_that_bounces_is_not_retried(state, monkeypatch):
    async def mx(domain):
        return "mx.example.net"
    monkeypatch.setattr(ef, "get_mx_host", mx)
    monkeypatch.setattr(ef, "_hunter_api_key", lambda: "")
    asked = []

    async def verify(email, mx_type, env):
        asked.append(email)
        return "invalid", False
    monkeypatch.setattr(ef, "_verify_candidate", verify)

    await find_email("Jane", "Doe", "example.vc", env=Env(reoon="k"), state=state,
                     known_emails=[("jd@example.vc", "Jane", "Doe")])
    assert asked == ["jd@example.vc"]
