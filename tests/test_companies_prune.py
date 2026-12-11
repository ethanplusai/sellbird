"""`sellbird companies prune`: applies today's filters to stored companies."""

import sqlite3
from types import SimpleNamespace

from sellbird.prune import prune_companies

ICP = SimpleNamespace(exclude_domains=["bigchain.example"], exclude_names=["Mega Brand"])


def _db(tmp_path):
    db = tmp_path / "s.db"
    with sqlite3.connect(db) as c:
        c.executescript("""
        CREATE TABLE companies (id TEXT PRIMARY KEY, name TEXT, domain TEXT);
        CREATE TABLE prospects (id TEXT PRIMARY KEY, company_id TEXT);
        CREATE TABLE observations (id TEXT PRIMARY KEY, company_id TEXT);
        CREATE TABLE suppressions (id TEXT PRIMARY KEY, kind TEXT, value TEXT,
                                   reason TEXT, source TEXT);
        CREATE UNIQUE INDEX u ON suppressions(kind, value);
        INSERT INTO companies VALUES ('a', 'Keep Me', 'keep.example'),
          ('b', 'Chain', 'shop.bigchain.example'), ('c', 'Mega Brand Sur', 'mb.example'),
          ('d', 'Has People', 'bigchain.example'), ('e', 'Farm', 'farm.example'),
          ('f', 'Portal', 'fincaraiz.com.co');
        INSERT INTO prospects VALUES ('p', 'd');
        INSERT INTO observations VALUES ('o1', 'b'), ('o2', 'a');
        """)
    return db


def _ids(rows):
    return sorted(r["id"] for r in rows)


def test_dry_run_changes_nothing(tmp_path):
    db = _db(tmp_path)
    res = prune_companies(db, ICP, apply=False, extra_domains=["farm.example"])
    assert _ids(res.delete) == ["b", "c", "e", "f"]
    assert _ids(res.suppress) == ["d"]
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT COUNT(*) FROM companies").fetchone()[0] == 6


def test_apply_deletes_empty_and_suppresses_contacted(tmp_path):
    db = _db(tmp_path)
    prune_companies(db, ICP, apply=True)
    with sqlite3.connect(db) as c:
        left = sorted(r[0] for r in c.execute("SELECT id FROM companies"))
        assert left == ["a", "d", "e"]  # e is not excluded without --domain
        assert c.execute("SELECT COUNT(*) FROM observations WHERE company_id='b'").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM observations WHERE company_id='a'").fetchone()[0] == 1
        assert c.execute("SELECT value FROM suppressions").fetchall() == [("bigchain.example",)]


def test_second_apply_is_a_no_op(tmp_path):
    db = _db(tmp_path)
    prune_companies(db, ICP, apply=True)
    again = prune_companies(db, ICP, apply=True)
    assert again.delete == []
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT COUNT(*) FROM suppressions").fetchone()[0] == 1
