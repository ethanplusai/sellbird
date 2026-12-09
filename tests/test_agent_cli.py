"""Tests for agent-first and human-in-the-loop CLI commands (sellbird.agent_cli)."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from sellbird.agent_cli import (
    _run_interactive_review,
    cmd_outbox_enhanced,
    cmd_prospects,
    cmd_replies,
    cmd_send,
    status_json_snapshot,
)
from sellbird.state import StateManager


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    """Point StateManager at a temporary SQLite database."""
    db_path = tmp_path / "sellbird.db"
    monkeypatch.setattr("sellbird.state.DB_PATH", db_path)
    return db_path


def _outbox_args(**overrides):
    base = dict(
        approve="",
        approve_all=False,
        reject="",
        review=False,
        show="",
        edit="",
        draft=False,
        to="",
        prospect_id="",
        name="",
        company="",
        title="",
        subject="",
        body="",
        body_file="",
        step=1,
        kind="sequence",
        campaign_id="",
        send_at="",
        status="pending_review",
        limit=50,
        json=True,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_agent_draft_edit_show_approve_flow(isolated_db, capsys):
    # 1. Agent drafts an email -> MUST land in pending_review (never auto-approved)
    cmd_outbox_enhanced(
        _outbox_args(
            draft=True,
            to="pharmacy@example.co.zw",
            name="Tendai Moyo",
            company="Express Care Pharmacy",
            title="Head Pharmacist",
            subject="Sealed inner-city pharmacy drops",
            body="Hi Tendai, would 3 free inner-city Harare runs help test our sealed tracking?",
        )
    )
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True
    item = out["item"]
    assert item["status"] == "pending_review"
    assert item["to_email"] == "pharmacy@example.co.zw"
    assert item["prospect_company"] == "Express Care Pharmacy"
    item_id = item["id"]

    # 2. Agent edits the pending draft -> stays pending_review
    cmd_outbox_enhanced(
        _outbox_args(
            edit=item_id,
            subject="Inner-city sealed pharmacy runs",
            body="Updated body with 3 free Harare trial runs.",
        )
    )
    edited = json.loads(capsys.readouterr().out)
    assert edited["ok"] is True
    assert edited["item"]["subject"] == "Inner-city sealed pharmacy runs"
    assert edited["item"]["status"] == "pending_review"

    # 3. Inspect full draft via --show
    cmd_outbox_enhanced(_outbox_args(show=item_id))
    shown = json.loads(capsys.readouterr().out)
    assert shown["id"] == item_id
    assert "3 free Harare trial runs" in shown["body"]

    # 4. Human approves via CLI
    cmd_outbox_enhanced(_outbox_args(approve=item_id))
    approved = json.loads(capsys.readouterr().out)
    assert approved["ok"] is True
    assert approved["approved"] == 1

    # 5. Editing an already-approved item is refused (atomic safety)
    cmd_outbox_enhanced(_outbox_args(edit=item_id, subject="Too late", body="Should not change"))
    refused = json.loads(capsys.readouterr().out)
    assert refused["ok"] is False
    assert refused["updated"] == 0


def test_interactive_human_review_loop(isolated_db):
    async def _run():
        state = StateManager()
        await state.init_db()
        id1 = await state.add_outbox_item(
            prospect_id="p1",
            to_email="one@example.co.zw",
            subject="Subj 1",
            body="Body 1",
            send_at="2026-12-09T10:00:00+00:00",
        )
        id2 = await state.add_outbox_item(
            prospect_id="p2",
            to_email="two@example.co.zw",
            subject="Subj 2",
            body="Body 2",
            send_at="2026-12-09T10:00:00+00:00",
        )
        id3 = await state.add_outbox_item(
            prospect_id="p3",
            to_email="three@example.co.zw",
            subject="Subj 3",
            body="Body 3",
            send_at="2026-12-09T10:00:00+00:00",
        )
        pending = await state.get_outbox(status="pending_review", limit=10)
        # Item 1: edit then approve; Item 2: reject; Item 3: skip
        answers = iter(["e", "a", "r", "s"])
        counts = await _run_interactive_review(
            state,
            pending,
            input_fn=lambda _prompt: next(answers),
            editor_fn=lambda s, b: (s + " (edited)", b + " (edited)"),
        )
        assert counts == {"approved": 1, "rejected": 1, "edited": 1, "skipped": 1}
        assert (await state.get_outbox_item(id1))["status"] == "approved"
        assert (await state.get_outbox_item(id1))["subject"] == "Subj 1 (edited)"
        assert (await state.get_outbox_item(id2))["status"] == "rejected"
        assert (await state.get_outbox_item(id3))["status"] == "pending_review"

    asyncio.run(_run())


def test_prospects_replies_status_and_send_dry_run(isolated_db, capsys):
    # Add prospect via CLI
    cmd_prospects(
        SimpleNamespace(
            add=True,
            show="",
            status="",
            search="",
            limit=20,
            email="ops@hararelab.co.zw",
            name="Rudo Ndlovu",
            company="Diamond MedLabs",
            title="Operations Manager",
            industry="diagnostic laboratory",
            phone="+263772000111",
            notes="Harare CBD lab",
            email_status="verified",
            json=True,
        )
    )
    added = json.loads(capsys.readouterr().out)
    assert added["ok"] is True
    pid = added["id"]

    # Search prospects
    cmd_prospects(
        SimpleNamespace(
            add=False, show="", status="", search="diamond", limit=20, json=True
        )
    )
    listed = json.loads(capsys.readouterr().out)
    assert listed["count"] == 1
    assert listed["prospects"][0]["id"] == pid

    # Draft + approve one item so send --dry-run sees it
    cmd_outbox_enhanced(
        _outbox_args(
            draft=True,
            prospect_id=pid,
            subject="Lab sample tracking",
            body="First 3 runs free in Harare CBD.",
            send_at="2020-01-01T00:00:00+00:00",
        )
    )
    draft_id = json.loads(capsys.readouterr().out)["item"]["id"]
    cmd_outbox_enhanced(_outbox_args(approve=draft_id))
    capsys.readouterr()

    # Send dry-run
    cmd_send(SimpleNamespace(dry_run=True, json=True))
    dry = json.loads(capsys.readouterr().out)
    assert dry["dry_run"] is True
    assert dry["due_approved_count"] == 1
    assert dry["due_items"][0]["id"] == draft_id

    # Replies list (empty)
    cmd_replies(SimpleNamespace(show="", status="", limit=10, json=True))
    reps = json.loads(capsys.readouterr().out)
    assert reps["count"] == 0

    # Status JSON snapshot
    snap = status_json_snapshot()
    assert snap["prospects_total"] == 1
    assert snap["outbox"]["approved"] == 1
