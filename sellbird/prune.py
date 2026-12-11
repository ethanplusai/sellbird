"""Remove companies the discovery filters would now drop.

Discovery filters (junk domains, ``icp.exclude_domains`` / ``exclude_names``)
only apply to new finds. This applies them to what is already stored.
A company with no contacts is deleted with its observations. One that already
has contacts is never deleted: its domain goes on the suppression list so it
is not emailed, and it is reported.
"""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from sellbird.collectors.discover import excluded_by_icp, is_junk


@dataclass
class PruneResult:
    delete: list[dict] = field(default_factory=list)
    suppress: list[dict] = field(default_factory=list)
    applied: bool = False


def _extra_icp(icp, domains: list[str], names: list[str]):
    class _Icp:
        exclude_domains = list(getattr(icp, "exclude_domains", None) or []) + domains
        exclude_names = list(getattr(icp, "exclude_names", None) or []) + names
    return _Icp()


def prune_companies(db_path: Path | str, icp, apply: bool = False,
                    extra_domains: list[str] | None = None,
                    extra_names: list[str] | None = None) -> PruneResult:
    """Find (and with ``apply``, handle) stored companies the filters exclude."""
    rule = _extra_icp(icp, extra_domains or [], extra_names or [])
    result = PruneResult(applied=apply)
    db = sqlite3.connect(str(db_path))
    db.row_factory = sqlite3.Row
    try:
        rows = db.execute("SELECT id, name, domain FROM companies").fetchall()
        for r in rows:
            domain, name = (r["domain"] or "").lower(), r["name"] or ""
            if not (is_junk(domain, name) or excluded_by_icp(domain, name, rule)):
                continue
            has_people = db.execute(
                "SELECT 1 FROM prospects WHERE company_id = ? LIMIT 1", (r["id"],)).fetchone()
            item = {"id": r["id"], "name": name, "domain": domain}
            (result.suppress if has_people else result.delete).append(item)
        if apply:
            with db:
                for it in result.delete:
                    db.execute("DELETE FROM observations WHERE company_id = ?", (it["id"],))
                    db.execute("DELETE FROM companies WHERE id = ?", (it["id"],))
                for it in result.suppress:
                    if it["domain"]:
                        db.execute(
                            "INSERT OR IGNORE INTO suppressions (id, kind, value, reason, source) "
                            "VALUES (?, 'domain', ?, 'manual', 'companies prune')",
                            (uuid.uuid4().hex, it["domain"]))
    finally:
        db.close()
    return result
