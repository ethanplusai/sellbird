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
    # New addresses created on the fly must default to unverified
    assert item["email_status"] == ""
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
            email_status="",
            json=True,
        )
    )
    added = json.loads(capsys.readouterr().out)
    assert added["ok"] is True
    assert added["prospect"]["email_status"] == ""
    assert added["prospect"]["email_verified"] is False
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


def test_send_only_drains_approved_outbox_and_never_stages_draft_campaigns(
    isolated_db, monkeypatch, capsys
):
    """Regression test: `sellbird send` must only drain approved due outbox items
    and never stage/deploy draft campaigns or send pending_review items."""
    from sellbird.agents.sender import Sender
    from sellbird.config import SellbirdConfig
    from sellbird.integrations.mail_provider import SendResult
    from sellbird.models.campaign import Campaign, EmailStep
    from sellbird.models.prospect import Prospect

    class _FakeMailProvider:
        name = "gmail"
        sent: list[dict] = []

        def is_configured(self) -> bool:
            return True

        async def send_email(self, to_email, subject, body, *args, **kwargs):
            self.sent.append({"to_email": to_email, "subject": subject, "body": body})
            return SendResult(ok=True, message_id="<msg-1@example.com>", thread_ref="t-1")

    fake_provider = _FakeMailProvider()
    fake_provider.sent = []

    cfg = SellbirdConfig(
        persona={
            "name": "Tinotenda",
            "company": "Kestrel Dispatch",
            "role": "BD",
            "email": "sender@example.com",
            "linkedin": "",
            "tone": "professional",
        },
        product={
            "name": "Kestrel Dispatch",
            "description": "Harare B2B courier",
            "pricing": "Per trip",
            "key_benefits": ["Tamper-evident seals"],
            "objection_responses": {},
        },
        icp={
            "industries": ["pharmacy"],
            "company_size": "5-100",
            "titles": ["Pharmacy Manager"],
            "geography": ["Harare"],
        },
        channels={
            "email": {
                "enabled": True,
                "provider": "gmail",
                "max_daily_sends": 20,
                "require_approval": True,
            }
        },
        compliance={
            "postal_address": "630 Churchill Ave, Harare",
            "opt_out_line": "Reply no thanks to opt out.",
        },
    )

    async def _seed():
        state = StateManager()
        await state.init_db()
        p_approved = await state.add_prospect(
            Prospect(
                first_name="A",
                last_name="One",
                email="approved@example.com",
                email_status="verified",
                email_verified=True,
                company="Approved Co",
            )
        )
        p_pending = await state.add_prospect(
            Prospect(
                first_name="B",
                last_name="Two",
                email="pending@example.com",
                email_status="verified",
                email_verified=True,
                company="Pending Co",
            )
        )
        p_draft_camp = await state.add_prospect(
            Prospect(
                first_name="C",
                last_name="Three",
                email="campaign@example.com",
                email_status="verified",
                email_verified=True,
                company="Campaign Co",
            )
        )
        # Seed a draft campaign that MUST NOT be staged or deployed by `sellbird send`
        camp_id = await state.add_campaign(
            Campaign(
                id="camp-draft-1",
                name="Draft Campaign",
                status="draft",
                prospect_ids=[p_draft_camp],
                sequence=[EmailStep(step=1, delay_days=0, subject="Hi", body="Campaign body")],
            )
        )
        approved_id = await state.add_outbox_item(
            prospect_id=p_approved,
            to_email="approved@example.com",
            subject="Approved subject",
            body="Short plain text approved message for testing.",
            send_at="2020-01-01T00:00:00",
            status="approved",
        )
        pending_id = await state.add_outbox_item(
            prospect_id=p_pending,
            to_email="pending@example.com",
            subject="Pending subject",
            body="Short plain text pending message for testing.",
            send_at="2020-01-01T00:00:00",
            status="pending_review",
        )
        return camp_id, approved_id, pending_id

    camp_id, approved_id, pending_id = asyncio.run(_seed())

    async def _forbid_stage(*args, **kwargs):
        raise AssertionError("sellbird send must not stage draft campaigns")

    async def _forbid_deploy(*args, **kwargs):
        raise AssertionError("sellbird send must not deploy campaigns")

    monkeypatch.setattr("sellbird.config.load_config", lambda *a, **kw: cfg)
    monkeypatch.setattr("sellbird.agents.sender.get_mail_provider", lambda *a, **kw: fake_provider)
    monkeypatch.setattr(Sender, "_stage_campaign_native", _forbid_stage)
    monkeypatch.setattr(Sender, "_deploy_campaign", _forbid_deploy)

    cmd_send(SimpleNamespace(dry_run=False, json=True))
    res = json.loads(capsys.readouterr().out)
    assert res["ok"] is True
    assert res["sent"] == 1
    assert [m["to_email"] for m in fake_provider.sent] == ["approved@example.com"]

    async def _verify():
        state = StateManager()
        await state.init_db()
        assert (await state.get_outbox_item(approved_id))["status"] == "sent"
        assert (await state.get_outbox_item(pending_id))["status"] == "pending_review"
        drafts = await state.get_campaigns_by_status("draft")
        assert any(c.id == camp_id for c in drafts)
        # Ensure no outbox row was created for the draft campaign prospect
        all_items = await state.get_outbox(status=None, limit=50)
        assert all(it["to_email"] != "campaign@example.com" for it in all_items)

    asyncio.run(_verify())
