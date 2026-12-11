---
name: sellbird-setup
description: Install and configure Sellbird in a checkout — venv, keys, product training, signals, connect. Use when someone is new to Sellbird or asks how to get it running.
---

# Set up Sellbird

Sellbird is a local outreach platform: it finds matching businesses, writes cold email, sends from the user's mailbox, and drafts replies. It runs on the user's machine. Approving sends, buying data and turning on autopilot are always their clicks.

## Prerequisites

- Python 3.11+
- A coding-agent plan Sellbird can call (Claude Code by default; Codex is opt-in in `sellbird.yaml`)
- An email provider they choose (Gmail recommended for low volume, or SMTP/IMAP, or legacy Instantly)

## Install

From the Sellbird checkout:

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -e .
python -m playwright install chromium
```

Copy `.env.example` to `.env` and fill only what they need. Prefer they edit `.env` themselves; never ask them to paste API keys into chat.

## Train the product

```bash
sellbird train https://example.com
```

That writes `sellbird.yaml` and product skills. Confirm signals next (`sellbird signals`, or the dashboard Signals screen) before discovery spends money. Start discovery free: `sellbird discover`.

## Connect this agent

```bash
sellbird connect
```

Have them run it in their own terminal (or watch while it runs). It shows the MCP entry and applies it only on yes. Restart the agent session afterwards. The plugin's `.mcp.json` matches the same launch shape Sellbird registers: `python3 -P -m sellbird mcp`.

## Ready checks

- `sellbird status` — pipeline summary
- `sellbird dashboard` — private local UI (do not print or repeat the unlock token)
- `sellbird warmup` — sending-domain readiness once a mailbox exists

Point them at the repo README and `docs/configuration.md` for keys and limits. Do not invent CLI flags.
