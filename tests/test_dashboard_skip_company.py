"""Skipping a company from the dashboard: the owner tells Sellbird to
leave a company alone, and can undo it.

Follows tests/test_dashboard_companies.py: a TestClient over a tmp
database, fictional .example companies only.
"""

import asyncio
import sqlite3
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import sellbird.config as sellbird_config
import sellbird.dashboard as dash
from sellbird.register import company_status
from sellbird.signals import seed_signal_catalog
from sellbird.state import StateManager

ORIGIN = "http://127.0.0.1:5555"
CONFIG = SimpleNamespace(
    icp=SimpleNamespace(industries=["forging company"], titles=["Managing Director"],
                        hiring_signals=["Forklift Operator"]),
    compliance=SimpleNamespace(do_not_contact=["blocked.example"]),
)
SKIP_SOURCE = "dashboard:skip-company"


@pytest.fixture
def env(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    db = tmp_path / "data" / "sellbird.db"
    monkeypatch.setattr(dash, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(dash, "DB_PATH", db)
    monkeypatch.setattr(dash, "PID_FILE", tmp_path / "data" / "sellbird.pid")
    monkeypatch.setattr(dash, "LOG_FILE", tmp_path / "data" / "sellbird.log")
    monkeypatch.setattr(sellbird_config, "load_config", lambda *a, **k: CONFIG)
    dash.token_store.configure(tmp_path / "data" / "dashboard-token")

    async def _init():
        state = StateManager(db_path=str(db))
        await state.init_db()
        await seed_signal_catalog(state)
    asyncio.run(_init())
    with sqlite3.connect(db) as c:
        c.executemany(
            "INSERT INTO companies (id, name, domain, website, industry, location, source, source_url) "
            "VALUES (?, ?, ?, ?, ?, ?, 'discover:test', ?)",
            [("c1", "Acme Forge", "acme.example", "https://acme.example", "forging company",
              "Springfield", "https://search.example/r1"),
             ("c2", "Quiet Mill", "quiet.example", "", "magazine", "Springfield", ""),
             ("c3", "Blocked Co", "blocked.example", "", "forging company", "Springfield", "")])
        c.execute("INSERT INTO prospects (id, company_id, first_name, last_name, title, email, "
                  "email_status, status) VALUES ('p1', 'c1', 'Nora', 'Vale', 'Managing Director', "
                  "'nora@acme.example', 'verified', 'new')")
    return {"token": dash.token_store.get(), "db": db}


@pytest.fixture
def client(env):
    with TestClient(dash.app, base_url=ORIGIN,
                    headers={"Authorization": f"Bearer {env['token']}"}) as c:
        yield c


def _row(client, company_id):
    return next(r for r in client.get("/api/companies").json() if r["id"] == company_id)


def _state(env):
    return StateManager(db_path=str(env["db"]))


def _skip(client, company_id="c1"):
    return client.post(f"/api/companies/{company_id}/skip", json={"confirm": True})


def _undo(client, company_id="c1"):
    return client.post(f"/api/companies/{company_id}/skip/undo", json={"confirm": True})


# ── The endpoint guards ──

def test_skip_requires_confirm(client):
    for body in ({}, {"confirm": False}, {"confirm": "yes"}):
        resp = client.post("/api/companies/c1/skip", json=body)
        assert resp.status_code == 400
    assert client.post("/api/companies/c1/skip").status_code == 400
    assert _row(client, "c1")["skipped"] is False


def test_skip_unknown_company_is_404(client):
    assert _skip(client, "nope").status_code == 404
    assert _undo(client, "nope").status_code == 404


def test_undo_requires_confirm(client):
    assert _skip(client).status_code == 200
    assert client.post("/api/companies/c1/skip/undo", json={}).status_code == 400
    assert _row(client, "c1")["skipped"] is True


def test_undo_when_not_skipped_is_refused(client):
    resp = _undo(client)
    assert resp.status_code == 409
    assert resp.json()["success"] is False


# ── What a skip does ──

def test_skip_marks_company_suppresses_domain_and_shows_in_register(client, env):
    resp = _skip(client)
    assert resp.status_code == 200
    assert resp.json() == {"success": True, "skipped": True}

    row = _row(client, "c1")
    assert row["skipped"] is True
    assert row["register_status"] == "Skipped"
    assert row["register_why"] == "Skipped by you from the dashboard"

    profile = client.get("/api/companies/c1/profile").json()
    assert profile["skipped"] is True
    assert profile["company"]["skipped"] is True
    assert profile["register"]["status"] == "Skipped"

    assert "Skipped" in client.get("/api/export/companies.csv").text

    async def check():
        state = _state(env)
        assert await state.company_skipped("c1") is True
        assert await state.is_suppressed("nora@acme.example") == "manual"
        rows = await state.list_suppressions()
        assert [(r["kind"], r["value"], r["source"]) for r in rows] == [
            ("domain", "acme.example", SKIP_SOURCE)]
    asyncio.run(check())


def test_undo_reverses_the_skip(client, env):
    assert _skip(client).status_code == 200
    resp = _undo(client)
    assert resp.status_code == 200
    assert resp.json() == {"success": True, "skipped": False}

    row = _row(client, "c1")
    assert row["skipped"] is False
    assert row["register_status"] == "Ready"  # back to what it was

    async def check():
        state = _state(env)
        assert await state.company_skipped("c1") is False
        assert await state.is_suppressed("nora@acme.example") is None
        assert await state.list_suppressions() == []
    asyncio.run(check())


def test_undo_keeps_a_suppression_added_separately(client, env):
    async def pre_add():
        await _state(env).add_suppression("domain", "acme.example", "manual",
                                          source="dashboard")
    asyncio.run(pre_add())
    assert _skip(client).status_code == 200
    assert _undo(client).status_code == 200

    async def check():
        state = _state(env)
        assert await state.company_skipped("c1") is False
        rows = await state.list_suppressions()
        assert [(r["value"], r["source"]) for r in rows] == [("acme.example", "dashboard")]
    asyncio.run(check())


def test_do_not_contact_still_wins_over_skip_in_the_register(client):
    # company_status checks the do-not-contact list before the skip flag.
    assert _skip(client, "c3").status_code == 200
    row = _row(client, "c3")
    assert row["skipped"] is True
    assert row["register_status"] == "Excluded"


# ── State level: skipped companies leave the rotation ──

def test_company_status_skipped():
    status, why = company_status({"domain": "acme.example"}, [], [], [], [], skipped=True)
    assert (status, why) == ("Skipped", "Skipped by you from the dashboard")
    # The default stays backwards compatible for existing callers.
    assert company_status({"domain": "acme.example"}, [], [], [], [])[0] != "Skipped"


def test_skipped_company_leaves_profile_and_prospect_rotation(client, env):
    async def rotation():
        state = _state(env)
        await state.init_db()
        return state

    async def check():
        state = await rotation()
        before_profile = {c["id"] for c in await state.companies_needing_profile()}
        before_count = await state.count_companies_needing_profile()
        before_prospects = {c["id"] for c in await state.companies_needing_prospects()}
        assert {"c1", "c2"} <= before_profile and "c2" in before_prospects

        assert _skip(client, "c2").status_code == 200

        after_profile = {c["id"] for c in await state.companies_needing_profile()}
        after_prospects = {c["id"] for c in await state.companies_needing_prospects()}
        assert "c2" not in after_profile and "c1" in after_profile
        assert await state.count_companies_needing_profile() == before_count - 1
        assert "c2" not in after_prospects and "c3" in after_prospects

        assert _undo(client, "c2").status_code == 200
        assert "c2" in {c["id"] for c in await state.companies_needing_profile()}
    asyncio.run(check())
