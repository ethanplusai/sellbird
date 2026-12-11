---
name: sellbird-campaigns
description: Check campaign health, pipeline stages and exports. Use when someone asks how outreach is doing or what Sellbird found.
---

# Campaigns and pipeline

Sellbird's loop (every ~15 minutes when `sellbird run` is up): read replies, then send approved mail, write sequences, prospect, or idle analytics — inside quiet hours and daily limits.

## Status

```bash
sellbird status
sellbird usage
```

With MCP connected and the dashboard up:

- `show_campaign_report` — one campaign: sent, replied, meetings, waiting for approval
- `show_today` — the short picture for the chat

## People and lists

- Stages move forward on reply, booking or opt-out; `proposal` and `won` are set by the user (People place or MCP stage tools).
- `sellbird export` — sequencer-ready CSV of deliverable addresses only (`--all` for the raw list).
- `sellbird import people.csv` — bring a list in (needs an `email` column); nobody is emailed until later.
- `sellbird discover --estimate` before any paid discovery; free OpenStreetMap first.

## Sending controls

```bash
sellbird sending pause
sellbird sending resume
```

Pause is fine to suggest when something looks wrong. Resume is their decision. Daily caps, quiet hours and opt-outs stay in force either way.

## Docs

Use `docs/how-it-works.md`, `docs/approval-and-sending.md` and `docs/signals-and-pipeline.md` in the checkout rather than inventing behaviour.
