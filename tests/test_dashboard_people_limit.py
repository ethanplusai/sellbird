"""How many people /api/prospects returns.

Agents (the MCP prospects_list tool) get the newest 200, as before. The
People page asks for more, so its filters and counts cover a whole
backfill, and nobody can ask for an unbounded list."""

import asyncio
import re
import sqlite3
from pathlib import Path

import sellbird.dashboard as dash
from tests.test_dashboard_signals import client  # noqa: F401  (fixture)
from sellbird.state import StateManager


def _seed(db, n):
    asyncio.run(StateManager(str(db)).init_db())
    with sqlite3.connect(db) as conn:
        conn.executemany(
            "INSERT INTO prospects (id, first_name, email, status, created_at) VALUES (?, ?, ?, 'new', ?)",
            [(f"p{i}", f"Person {i}", f"person{i}@example.com", f"2026-10-01T00:{i // 60:02d}:{i % 60:02d}")
             for i in range(n)])
    conn.close()


def test_the_default_stays_200_for_agents(client):
    _seed(client.db_path, 210)
    rows = client.get("/api/prospects").json()
    assert len(rows) == 200
    assert rows[0]["id"] == "p209"   # newest first


def test_the_people_page_can_ask_for_more(client):
    _seed(client.db_path, 210)
    assert len(client.get("/api/prospects?limit=1000").json()) == 210
    assert len(client.get("/api/prospects?limit=5").json()) == 5


def test_the_limit_is_clamped(client):
    _seed(client.db_path, 3)
    assert len(client.get("/api/prospects?limit=0").json()) == 1
    assert len(client.get("/api/prospects?limit=-7").json()) == 1
    assert client.get("/api/prospects?limit=lots").status_code == 422


def test_the_page_asks_for_exactly_the_ceiling():
    source = (Path(__file__).resolve().parent.parent / "sellbird" / "web" / "app.js").read_text(encoding="utf-8")
    loaded = int(re.search(r"^const PEOPLE_LOADED = (\d+);", source, re.M).group(1))
    assert loaded == dash.PROSPECTS_MAX_LIMIT
    assert "api('/api/prospects?limit=' + PEOPLE_LOADED)" in source
