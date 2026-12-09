"""Agent-first and human-in-the-loop CLI commands for Sellbird.

Lets coding agents inspect pipeline state, add prospects, queue drafts into
`pending_review`, edit pending drafts, and dry-run sends via structured JSON
or plain text — while humans review, edit, approve, reject, and dispatch
directly from the terminal without needing the browser dashboard.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _emit_json(payload) -> None:
    print(json.dumps(payload, indent=2, default=str))


def _read_body(body: str | None, body_file: str | None) -> str:
    if body_file:
        if body_file == "-":
            return sys.stdin.read()
        return Path(body_file).read_text(encoding="utf-8")
    return body or ""


def _open_in_editor(subject: str, body: str) -> tuple[str, str] | None:
    """Open a draft in $EDITOR / $VISUAL. Returns (subject, body) or None if unchanged/aborted."""
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "nano"
    template = f"Subject: {subject}\n\n{body}\n"
    with tempfile.NamedTemporaryFile("w+", suffix=".eml.txt", delete=False, encoding="utf-8") as tf:
        tf.write(template)
        tmp_path = tf.name
    try:
        rc = subprocess.call([editor, tmp_path])
        if rc != 0:
            return None
        edited = Path(tmp_path).read_text(encoding="utf-8")
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    lines = edited.splitlines()
    new_subject = subject
    body_start = 0
    if lines and lines[0].lower().startswith("subject:"):
        new_subject = lines[0].split(":", 1)[1].strip()
        body_start = 1
        if body_start < len(lines) and not lines[body_start].strip():
            body_start += 1
    new_body = "\n".join(lines[body_start:]).strip()
    if not new_subject or not new_body:
        return None
    if new_subject == subject and new_body == body.strip():
        return None
    return new_subject, new_body


async def _enrich_outbox_item(state, item: dict) -> dict:
    """Attach prospect name/company/title context to an outbox row."""
    out = dict(item)
    pid = item.get("prospect_id") or ""
    if pid:
        p = await state.get_prospect(pid)
        if p:
            out["prospect_name"] = f"{p.first_name} {p.last_name}".strip()
            out["prospect_company"] = p.company
            out["prospect_title"] = p.title
            out["prospect_industry"] = p.industry
            out["email_status"] = p.email_status
    return out


async def _run_interactive_review(
    state,
    items: list[dict],
    input_fn: Callable[[str], str] = input,
    editor_fn: Callable[[str, str], tuple[str, str] | None] = _open_in_editor,
) -> dict:
    """Step through pending_review drafts one by one for human CLI approval."""
    counts = {"approved": 0, "rejected": 0, "edited": 0, "skipped": 0}
    total = len(items)
    if not items:
        print("\n  Nothing awaiting review.\n")
        return counts

    for idx, raw_item in enumerate(items, 1):
        item = await _enrich_outbox_item(state, raw_item)
        while True:
            who = item.get("prospect_name") or item.get("to_email")
            comp = f" ({item['prospect_company']})" if item.get("prospect_company") else ""
            title = f" — {item['prospect_title']}" if item.get("prospect_title") else ""
            print(f"\n  [{idx}/{total}] Draft {item['id']}  |  step {item['step']} ({item['kind']})")
            print("  " + "=" * 64)
            print(f"  To:      {who}{comp}{title} <{item['to_email']}>")
            print(f"  Send at: {(item.get('send_at') or '')[:19]}")
            if item.get("review_reason"):
                print(f"  Held:    {item['review_reason']}")
            print(f"  Subject: {item['subject']}")
            print("  " + "-" * 64)
            for line in (item.get("body") or "").splitlines():
                print(f"  {line}")
            print("  " + "-" * 64)

            try:
                choice = input_fn("  [a]pprove  [r]eject  [e]dit  [s]kip  [q]uit > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\n  Review ended.\n")
                return counts

            if choice in ("a", "approve"):
                n = await state.approve_outbox(item["id"])
                if n:
                    counts["approved"] += 1
                    print("  ✓ Approved.")
                else:
                    print("  ! Could not approve (already changed?).")
                break
            elif choice in ("r", "reject"):
                n = await state.reject_outbox_item(item["id"])
                if n:
                    counts["rejected"] += 1
                    print("  ✗ Rejected.")
                else:
                    print("  ! Could not reject (already changed?).")
                break
            elif choice in ("e", "edit"):
                edited = editor_fn(item["subject"], item["body"])
                if edited:
                    new_subj, new_body = edited
                    n = await state.edit_outbox_draft(item["id"], new_subj, new_body)
                    if n:
                        item["subject"] = new_subj
                        item["body"] = new_body
                        counts["edited"] += 1
                        print("  ✎ Draft updated (still pending approval).")
                    else:
                        print("  ! Could not update draft.")
                else:
                    print("  No changes made.")
            elif choice in ("s", "skip", ""):
                counts["skipped"] += 1
                print("  → Skipped.")
                break
            elif choice in ("q", "quit"):
                print(
                    f"\n  Review summary: {counts['approved']} approved, "
                    f"{counts['rejected']} rejected, {counts['edited']} edited, "
                    f"{counts['skipped']} skipped.\n"
                )
                return counts
            else:
                print("  Please enter a, r, e, s, or q.")

    print(
        f"\n  Review complete: {counts['approved']} approved, "
        f"{counts['rejected']} rejected, {counts['edited']} edited, "
        f"{counts['skipped']} skipped.\n"
    )
    return counts


def cmd_outbox_enhanced(args) -> None:
    """Review, inspect, draft, edit, approve, or reject queued outgoing emails."""
    from sellbird.models.prospect import Prospect
    from sellbird.state import StateManager

    async def _run():
        state = StateManager()
        await state.init_db()
        as_json = bool(getattr(args, "json", False))

        # 1. Queue a new draft (ALWAYS pending_review — never auto-approved)
        if getattr(args, "draft", False):
            to_email = (getattr(args, "to", "") or "").strip().lower()
            subject = (getattr(args, "subject", "") or "").strip()
            body = _read_body(getattr(args, "body", None), getattr(args, "body_file", None)).strip()
            prospect_id = (getattr(args, "prospect_id", "") or "").strip()
            if not to_email and prospect_id:
                p = await state.get_prospect(prospect_id)
                if p and p.email:
                    to_email = p.email.strip().lower()
            if not to_email or not subject or not body:
                msg = "Drafting requires --to (or --prospect-id with email), --subject, and --body/--body-file."
                if as_json:
                    _emit_json({"ok": False, "error": msg})
                else:
                    print(f"\n  Error: {msg}\n")
                sys.exit(2)

            if not prospect_id:
                existing = await state.get_prospect_by_email(to_email)
                if existing:
                    prospect_id = existing.id
                else:
                    full_name = (getattr(args, "name", "") or "").strip()
                    parts = full_name.split(None, 1) if full_name else []
                    first = parts[0] if parts else ""
                    last = parts[1] if len(parts) > 1 else ""
                    prospect_id = await state.add_prospect(
                        Prospect(
                            first_name=first,
                            last_name=last,
                            email=to_email,
                            email_status="",
                            email_verified=False,
                            company=(getattr(args, "company", "") or "").strip(),
                            title=(getattr(args, "title", "") or "").strip(),
                            source="agent_cli",
                        ),
                        lead_source="agent_cli",
                    )

            send_at = (getattr(args, "send_at", "") or "").strip() or _utcnow_iso()
            item_id = await state.add_outbox_item(
                prospect_id=prospect_id,
                to_email=to_email,
                subject=subject,
                body=body,
                send_at=send_at,
                status="pending_review",
                campaign_id=(getattr(args, "campaign_id", "") or "").strip(),
                step=int(getattr(args, "step", 1) or 1),
                kind=(getattr(args, "kind", "sequence") or "sequence").strip(),
            )
            if not item_id:
                msg = "Draft slot already exists for this (campaign, prospect, step)."
                if as_json:
                    _emit_json({"ok": False, "error": msg, "prospect_id": prospect_id})
                else:
                    print(f"\n  {msg}\n")
                sys.exit(1)

            item = await state.get_outbox_item(item_id)
            if as_json:
                _emit_json({"ok": True, "item": await _enrich_outbox_item(state, item)})
            else:
                print(f"\n  Draft queued for human approval: [{item_id}] → {to_email}")
                print(f"  Subject: {subject}")
                print(f"  Review:  sellbird outbox --show {item_id}  |  sellbird outbox --review\n")
            return

        # 2. Edit an existing pending_review draft
        edit_id = getattr(args, "edit", None)
        if edit_id:
            item = await state.get_outbox_item(edit_id)
            if not item:
                msg = f"No outbox item with id '{edit_id}'."
                if as_json:
                    _emit_json({"ok": False, "error": msg})
                else:
                    print(f"\n  {msg}\n")
                sys.exit(1)
            new_subject = (getattr(args, "subject", None) or "").strip() or item["subject"]
            raw_body = _read_body(getattr(args, "body", None), getattr(args, "body_file", None)).strip()
            new_body = raw_body or item["body"]
            n = await state.edit_outbox_draft(edit_id, new_subject, new_body)
            if as_json:
                updated = await state.get_outbox_item(edit_id)
                _emit_json({"ok": bool(n), "updated": n, "item": updated})
            else:
                print(f"\n  {'Draft updated (still awaiting approval).' if n else 'Could not edit (must be pending_review).'}\n")
            return

        # 3. Show full details of a single outbox item
        show_id = getattr(args, "show", None)
        if show_id:
            item = await state.get_outbox_item(show_id)
            if not item:
                msg = f"No outbox item with id '{show_id}'."
                if as_json:
                    _emit_json({"ok": False, "error": msg})
                else:
                    print(f"\n  {msg}\n")
                sys.exit(1)
            enriched = await _enrich_outbox_item(state, item)
            if as_json:
                _emit_json(enriched)
            else:
                who = enriched.get("prospect_name") or enriched["to_email"]
                comp = f" ({enriched['prospect_company']})" if enriched.get("prospect_company") else ""
                print(f"\n  Draft [{enriched['id']}] — {enriched['status']}  |  step {enriched['step']} ({enriched['kind']})")
                print("  " + "=" * 64)
                print(f"  To:      {who}{comp} <{enriched['to_email']}>")
                print(f"  Send at: {(enriched.get('send_at') or '')[:19]}")
                print(f"  Subject: {enriched['subject']}")
                print("  " + "-" * 64)
                for line in (enriched.get("body") or "").splitlines():
                    print(f"  {line}")
                print("  " + "-" * 64)
                if enriched["status"] == "pending_review":
                    print(f"  Approve: sellbird outbox --approve {enriched['id']}   |   Reject: sellbird outbox --reject {enriched['id']}\n")
                else:
                    print()
            return

        # 4. Interactive human review loop
        if getattr(args, "review", False):
            pending = await state.get_outbox(status="pending_review", limit=int(getattr(args, "limit", 50) or 50))
            await _run_interactive_review(state, pending)
            return

        # 5. Existing approve / approve-all / reject flags
        if args.approve_all:
            n = await state.approve_outbox()
            held = await state.count_held_for_review()
            if as_json:
                _emit_json({"ok": True, "approved": n, "held_for_review": held})
            else:
                print(f"\n  Approved {n} email(s). They'll send on schedule.")
                if held:
                    print(f"  {held} email(s) Sellbird held for review were left out: read each one,")
                    print("  then approve it with --approve <id>.")
                print()
            return

        if args.approve:
            n = await state.approve_outbox(args.approve)
            if as_json:
                _emit_json({"ok": bool(n), "approved": n, "id": args.approve})
            else:
                print(f"\n  {'Approved.' if n else 'No pending item with that id.'}\n")
            return

        if args.reject:
            n = await state.reject_outbox_item(args.reject)
            if as_json:
                _emit_json({"ok": bool(n), "rejected": n, "id": args.reject})
            else:
                print(f"\n  {'Rejected.' if n else 'Nothing waiting to send with that id (already sending or sent?).'}\n")
            return

        # 6. List outbox items
        status_filter = getattr(args, "status", "pending_review") or "pending_review"
        limit = int(getattr(args, "limit", 50) or 50)
        query_status = None if status_filter == "all" else status_filter
        items = await state.get_outbox(status=query_status, limit=limit)
        paused = await state.get_setting("sending_paused")

        if as_json:
            enriched = [await _enrich_outbox_item(state, it) for it in items]
            _emit_json({
                "status_filter": status_filter,
                "sending_paused": paused or "",
                "count": len(enriched),
                "items": enriched,
            })
            return

        if paused:
            print(f"\n  ⚠ SENDING PAUSED: {paused}")
            print("  Resume with: sellbird sending resume")

        if status_filter == "pending_review":
            approved = await state.get_outbox(status="approved", limit=10)
            print(f"\n  Outbox — {len(items)} awaiting approval, {len(approved)}+ approved/scheduled")
        else:
            print(f"\n  Outbox ({status_filter}) — {len(items)} item(s)")
        print("  " + "=" * 60)
        for item in items:
            print(
                f"\n  [{item['id']}] step {item['step']} ({item['kind']}, {item['status']}) "
                f"→ {item['to_email']}  (send {(item.get('send_at') or '')[:16]})"
            )
            print(f"  Subject: {item['subject']}")
            body_preview = (item["body"][:200] + "...") if len(item["body"]) > 200 else item["body"]
            for line in body_preview.splitlines():
                print(f"    {line}")
        if items and status_filter == "pending_review":
            print("\n  Review interactively: sellbird outbox --review")
            print("  Inspect full draft:   sellbird outbox --show <id>")
            print("  Approve / Reject:     sellbird outbox --approve <id>  |  --reject <id>  |  --approve-all\n")
        elif not items:
            print("  Nothing found.\n")
        else:
            print()

    asyncio.run(_run())


def cmd_prospects(args) -> None:
    """List, inspect, or add prospects from the CLI (agent & human friendly)."""
    from sellbird.models.prospect import Prospect
    from sellbird.state import StateManager

    async def _run():
        state = StateManager()
        await state.init_db()
        as_json = bool(getattr(args, "json", False))

        # 1. Show one prospect
        if getattr(args, "show", None):
            rec = await state.person_record(args.show)
            if not rec:
                msg = f"No prospect with id '{args.show}'."
                if as_json:
                    _emit_json({"ok": False, "error": msg})
                else:
                    print(f"\n  {msg}\n")
                sys.exit(1)
            if as_json:
                _emit_json(rec)
            else:
                p = rec.get("prospect") or rec
                print(f"\n  Prospect [{p.get('id', args.show)}]")
                print("  " + "=" * 60)
                print(f"  Name:     {p.get('first_name', '')} {p.get('last_name', '')}".strip())
                print(f"  Email:    {p.get('email', '')} ({p.get('email_status', '') or 'unverified'})")
                print(f"  Company:  {p.get('company', '')}")
                print(f"  Title:    {p.get('title', '')}")
                print(f"  Industry: {p.get('industry', '')}")
                print(f"  Status:   {p.get('status', '')}")
                if p.get("phone"):
                    print(f"  Phone:    {p['phone']}")
                if p.get("personalization_notes"):
                    print(f"  Notes:    {p['personalization_notes']}")
                print()
            return

        # 2. Add a prospect (never emails anyone)
        if getattr(args, "add", False):
            email = (getattr(args, "email", "") or "").strip().lower()
            if not email:
                msg = "Adding a prospect requires --email."
                if as_json:
                    _emit_json({"ok": False, "error": msg})
                else:
                    print(f"\n  Error: {msg}\n")
                sys.exit(2)
            full_name = (getattr(args, "name", "") or "").strip()
            parts = full_name.split(None, 1) if full_name else []
            first = parts[0] if parts else ""
            last = parts[1] if len(parts) > 1 else ""
            email_status = (getattr(args, "email_status", "") or "").strip()
            pid = await state.add_prospect(
                Prospect(
                    first_name=first,
                    last_name=last,
                    email=email,
                    email_status=email_status,
                    email_verified=(email_status == "verified"),
                    phone=(getattr(args, "phone", "") or "").strip(),
                    company=(getattr(args, "company", "") or "").strip(),
                    title=(getattr(args, "title", "") or "").strip(),
                    industry=(getattr(args, "industry", "") or "").strip(),
                    personalization_notes=(getattr(args, "notes", "") or "").strip(),
                    source="agent_cli",
                ),
                lead_source="agent_cli",
            )
            p = await state.get_prospect(pid)
            if as_json:
                _emit_json({"ok": True, "id": pid, "prospect": p.model_dump(mode="json") if p else None})
            else:
                print(f"\n  Prospect saved: [{pid}] {full_name or email} <{email}>\n")
            return

        # 3. List/search prospects
        status_filter = (getattr(args, "status", "") or "").strip()
        search = (getattr(args, "search", "") or "").strip().lower()
        limit = int(getattr(args, "limit", 50) or 50)

        async with state._connect() as db:
            import aiosqlite
            db.row_factory = aiosqlite.Row
            sql = "SELECT * FROM prospects WHERE 1=1"
            params: list = []
            if status_filter:
                sql += " AND status = ?"
                params.append(status_filter)
            if search:
                like = f"%{search}%"
                sql += " AND (LOWER(email) LIKE ? OR LOWER(company) LIKE ? OR LOWER(first_name || ' ' || last_name) LIKE ? OR LOWER(industry) LIKE ?)"
                params.extend([like, like, like, like])
            sql += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)
            cursor = await db.execute(sql, params)
            rows = [dict(r) for r in await cursor.fetchall()]

        if as_json:
            _emit_json({"count": len(rows), "prospects": rows})
            return

        print(f"\n  Prospects — {len(rows)} shown")
        print("  " + "=" * 60)
        for r in rows:
            name = f"{r.get('first_name') or ''} {r.get('last_name') or ''}".strip() or "(unnamed)"
            comp = f" @ {r['company']}" if r.get("company") else ""
            print(f"  [{r['id']}] {name}{comp} <{r.get('email') or ''}>  [{r.get('status')}/{r.get('email_status') or '-'}]")
        if not rows:
            print("  No matching prospects.")
        print()

    asyncio.run(_run())


def cmd_replies(args) -> None:
    """List or inspect prospect conversations/replies from the CLI."""
    from sellbird.state import StateManager

    async def _run():
        state = StateManager()
        await state.init_db()
        as_json = bool(getattr(args, "json", False))

        show_id = getattr(args, "show", None)
        if show_id:
            convo = await state.get_conversation(show_id)
            if not convo:
                msg = f"No conversation with id '{show_id}'."
                if as_json:
                    _emit_json({"ok": False, "error": msg})
                else:
                    print(f"\n  {msg}\n")
                sys.exit(1)
            data = convo.model_dump(mode="json")
            if as_json:
                _emit_json(data)
            else:
                print(f"\n  Conversation [{data['id']}] — {data.get('status')} ({data.get('channel')})")
                print("  " + "=" * 60)
                for m in data.get("messages") or []:
                    who = m.get("sender") or m.get("direction") or ""
                    ts = str(m.get("timestamp") or "")[:19]
                    print(f"\n  [{ts}] {who}:")
                    for line in (m.get("content") or m.get("body") or "").splitlines():
                        print(f"    {line}")
                print()
            return

        status_filter = (getattr(args, "status", "") or "").strip()
        limit = int(getattr(args, "limit", 30) or 30)
        async with state._connect() as db:
            import aiosqlite
            db.row_factory = aiosqlite.Row
            sql = "SELECT * FROM conversations WHERE 1=1"
            params: list = []
            if status_filter:
                sql += " AND status = ?"
                params.append(status_filter)
            sql += " ORDER BY updated_at DESC LIMIT ?"
            params.append(limit)
            cursor = await db.execute(sql, params)
            rows = [dict(r) for r in await cursor.fetchall()]

        if as_json:
            _emit_json({"count": len(rows), "conversations": rows})
            return

        print(f"\n  Replies / Conversations — {len(rows)} shown")
        print("  " + "=" * 60)
        for r in rows:
            print(f"  [{r['id']}] prospect={r.get('prospect_id')}  status={r.get('status')}  updated={str(r.get('updated_at') or '')[:16]}")
        if not rows:
            print("  No conversations yet.")
        print()

    asyncio.run(_run())


def cmd_send(args) -> None:
    """Drain already-approved due outbox emails through Sellbird's safety gate."""
    from sellbird.agents.sender import Sender
    from sellbird.config import load_config, load_env
    from sellbird.state import StateManager

    async def _run():
        config = load_config()
        env = load_env()
        state = StateManager()
        await state.init_db()
        as_json = bool(getattr(args, "json", False))
        dry_run = bool(getattr(args, "dry_run", False))

        paused = await state.get_setting("sending_paused")
        now_iso = _utcnow_iso()
        due = await state.get_outbox(status="approved", due_before=now_iso, limit=100)
        pending = await state.get_outbox(status="pending_review", limit=100)

        if dry_run:
            payload = {
                "dry_run": True,
                "sending_paused": paused or "",
                "due_approved_count": len(due),
                "pending_review_count": len(pending),
                "due_items": [
                    {
                        "id": it["id"],
                        "to_email": it["to_email"],
                        "subject": it["subject"],
                        "step": it["step"],
                        "send_at": it["send_at"],
                    }
                    for it in due
                ],
            }
            if as_json:
                _emit_json(payload)
            else:
                if paused:
                    print(f"\n  ⚠ SENDING PAUSED: {paused}")
                print(f"\n  Send dry-run — {len(due)} approved email(s) due now ({len(pending)} still awaiting approval)")
                print("  " + "=" * 60)
                for it in due:
                    print(f"  [{it['id']}] → {it['to_email']}  |  {it['subject']}")
                if not due:
                    print("  Nothing approved and due right now.")
                print()
            return

        if paused:
            msg = f"Sending is paused: {paused}. Run 'sellbird sending resume' first."
            if as_json:
                _emit_json({"ok": False, "error": msg})
            else:
                print(f"\n  ⚠ {msg}\n")
            sys.exit(1)

        sent_before = await state.count_outbox_sent()
        sender = Sender(None, state, config, env)
        if not sender.is_native:
            msg = f"Provider '{config.channels.email.provider}' does not use the native outbox."
            if as_json:
                _emit_json({"ok": False, "error": msg})
            else:
                print(f"\n  {msg}\n")
            sys.exit(1)
        await sender.drain_approved_outbox()
        sent_after = await state.count_outbox_sent()
        sent_now = max(0, sent_after - sent_before)

        if as_json:
            _emit_json({"ok": True, "sent": sent_now, "total_sent": sent_after})
        else:
            print(f"\n  Send pass complete: {sent_now} email(s) sent ({sent_after} total sent).\n")

    asyncio.run(_run())


def status_json_snapshot() -> dict:
    """Return a structured JSON snapshot of Sellbird's pipeline status."""
    from sellbird.state import StateManager

    async def _collect():
        state = StateManager()
        await state.init_db()
        by_status = await state.count_prospects_by_status()
        pending = await state.get_outbox(status="pending_review", limit=500)
        approved = await state.get_outbox(status="approved", limit=500)
        sent_total = await state.count_outbox_sent()
        sent_today = await state.count_outbox_sent_today()
        paused = await state.get_setting("sending_paused")
        async with state._connect() as db:
            co_count = (await (await db.execute("SELECT COUNT(*) FROM companies")).fetchone())[0]
        return {
            "companies": co_count,
            "prospects_by_status": by_status,
            "prospects_total": sum(by_status.values()),
            "outbox": {
                "pending_review": len(pending),
                "approved": len(approved),
                "sent_today": sent_today,
                "sent_total": sent_total,
            },
            "sending_paused": paused or "",
        }

    return asyncio.run(_collect())
