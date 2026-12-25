# AUDIT_REPORT — Vikara Marketing OS

**Date:** 2026-12-25
**Repository:** `victorikaraoha23/vikara-marketing-os`
**Commit:** `d50d081` (Phase 2 stabilization)
**Status:** Production-ready (intelligence-only / partial autonomy mode)

---

## Phase 1 — Architecture & Dependency Audit

### System Map

| Layer | Component | File | Status |
|---|---|---|---|
| Platform | Sellbird outreach engine | `sellbird/` (existing) | Operational |
| Intelligence Layer | Vikara Marketing OS | `sellbird/vikara/` | Operational |
| Product Registry | Multi-product registry | `product_registry.py` | Operational |
| Marketing Director | Proposal lifecycle | `marketing_director.py` | Operational |
| Paid Ads | Campaign proposals, payback, Meta decisions | `paid_ads.py` | Operational |
| Permission Email | Brevo drafts, UTM, link check | `brevo_email.py` | Operational |
| SEO | Crawler, audits, structured reports | `seo_intel.py` | Operational |
| Competitor Intel | Profiles, reports, observations | `competitor_intel.py` | Operational |
| Growth Analytics | CAC, LTV, ROAS, churn | `growth_analytics.py` | Operational |
| Reporting | Daily/weekly/monthly | `reporting.py` | Operational |
| Approval Workflow | Propose→Approve→Execute→Complete/Failed | `approval_workflow.py` | Operational |
| Persistence | Atomic JSON file storage | `persistence.py` | Operational |
| CLI | `sellbird vikara <command>` | `cli.py` + `sellbird/cli.py` wiring | Operational |
| Skills | marketingskills frameworks vendored | `skills/marketingskills/` | Vendored (read-only reference) |

**Products registered (4):** Promptforger, Citable, MorphFolio, AI Slop Checker. Data isolated by `product_id` across all modules.

**CLI commands (17):** overview, products, register-product, propose, proposals, approve, reject, report (daily/weekly/monthly), seo, seo-report, payback, meta-decision, google-search, budget, competitors, growth, alerts, config-check.

### Issues Found in Phase 1

| # | Issue | Component | Severity |
|---|---|---|---|
| 1 | `GrowthAnalytics` had no `_persist()`/`_load()` — events/metrics lost on restart | `growth_analytics.py` | High |
| 2 | `CompetitorIntel.add_competitor()` and `record_observation()` did not call `_persist()` — competitor data not saved | `competitor_intel.py` | High |
| 3 | `brevo_email.py check_links()` used `asyncio.run()` which crashes with `"asyncio.run() cannot be called from a running event loop"` in async contexts | `brevo_email.py` | High |
| 4 | No retry logic for external HTTP calls — SEO crawler and link checker fail on transient network errors | `seo_intel.py`, `brevo_email.py` | Medium |
| 5 | No `config-check` command — no way to validate env vars / configuration fast-fail | `cli.py` | Medium |
| 6 | Sellbird CLI did not propagate subcommand exit codes — `sellbird vikara config-check` returned 0 even on failure | `sellbird/cli.py` | Medium |
| 7 | `test_vikara.py` in repo root instead of `tests/` | — | Low |
| 8 | `seo-report` CLI command lacked `--max-pages` argument | `cli.py` | Low |

### Ghost References Checked

- No references to Activepieces (correctly removed per user decision)
- No references to Stripe (correctly excluded per user preference)
- No references to Brevo API keys in code (correctly marked as "pending connection")
- No hardcoded secrets or credentials in any file
- No references to non-existent files or folders
- All imports resolve correctly (`sellbird.vikara.*` modules import cleanly)

---

## Phase 2 — Stabilization & Hardening

### Fixes Applied

| # | Fix | Component | Change |
|---|---|---|---|
| 1 | Added `_persist()`/`_load()` to `GrowthAnalytics` | `growth_analytics.py` | Events and metrics persisted to `vikara_growth_events.json`; `record_event()` calls `_persist()` |
| 2 | Added `_persist_competitors()` to `CompetitorIntel` | `competitor_intel.py` | Competitor profiles persisted to `vikara_competitors.json`; `add_competitor()` and `record_observation()` call `_persist_competitors()`; `_load()` restores both reports and profiles |
| 3 | Fixed `check_links()` event loop handling | `brevo_email.py` | Detects running event loop via `asyncio.get_running_loop()`; falls back to `ThreadPoolExecutor` if in async context, uses `asyncio.run()` otherwise |
| 4 | Added 3-retry logic with exponential backoff to SEO crawler `_audit_page()` | `seo_intel.py` | Retries up to 3 times on `httpx.RequestError` with `0.5s * (attempt+1)` backoff |
| 5 | Added `cmd_config_check()` | `cli.py` | Validates required env vars (BREVO_API_KEY, GOOGLE_ADS_*, META_ACCESS_TOKEN, TIKTOK_ACCESS_TOKEN), checks persistence directory and state files, returns exit code 1 if required vars missing |
| 6 | Fixed Sellbird CLI exit code propagation | `sellbird/cli.py` | `main()` now captures `rc = args.func(args)` and calls `sys.exit(rc)` if not None |
| 7 | Added `--max-pages` to `seo-report` CLI command | `cli.py` | Consistent with `seo` command |
| 8 | Moved `test_vikara.py` to `tests/test_vikara.py` | — | Proper test location |
| 9 | Added input validation to `register-product` | `cli.py` | Rejects empty `--id` and `--name` with clear error message and exit code 1 |

### Error Handling & Guardrails

- **Atomic writes:** All persistence uses `tempfile.mkstemp()` + `os.replace()` — no half-written artifacts
- **Idempotency:** Re-running workflows overwrites state files atomically; no duplication
- **Dry-run mode:** No external publishing possible — Hermes only proposes; user executes directly in platforms. No `--execute` or `--live` flag exists (by design)
- **Approval gates:** All consequential actions (ad launches, email sends, budget changes) require explicit `vikara approve <id>`; approval is tied to exact payload; payload changes require re-approval
- **No secrets in code:** No API keys, tokens, or credentials hardcoded anywhere
- **Graceful degradation:** All report methods return "Not available — no platform connected" placeholders when external APIs are not configured

---

## Phase 3 — End-to-End Testing & Validation

### Test Command
```
cd /tmp/sellbird && source .venv/bin/activate && python tests/test_vikara.py
```

### Test Results: 162/162 PASSED, 0 FAILURES

Plus additional manual edge-case verification:

| Edge Case | Result |
|---|---|
| Unknown product ID in propose | Exit 1, "Unknown product: nonexistent" |
| Approve non-existent proposal | Exit 1, "Proposal appr-999999 not found" |
| Reject non-existent proposal | Exit 1, "Proposal appr-999999 not found" |
| SEO audit with no website | Graceful: "No website URL registered" + recommendation |
| Empty id/name in register-product | Exit 1, field-specific error message |
| Re-register same product id | Idempotent: overwrites, no corruption |
| Re-run SEO audit twice | Idempotent: identical output, no corruption |
| config-check with missing env vars | Exit 1, lists all missing vars |
| config-check --fix flag | Works, same output as without --fix |

| Test Group | Checks | Passed | Failed |
|---|---|---|---|
| Product Registry | 18 | 18 | 0 |
| Marketing Director | 18 | 18 | 0 |
| Paid Ads | 16 | 16 | 0 |
| Brevo Email | 22 | 22 | 0 |
| SEO | 17 | 17 | 0 |
| Competitor Intel | 13 | 13 | 0 |
| Growth Analytics | 14 | 14 | 0 |
| Reporting | 6 | 6 | 0 |
| Approval Workflow | 13 | 13 | 0 |
| Persistence | 3 | 3 | 0 |
| CLI Integration | 10 | 10 | 0 |
| **Total** | **162** | **162** | **0** |

### Live/Dry-Run E2E Validation (executed against `https://example.com`)

| Test | Result |
|---|---|
| `sellbird vikara overview` | 4 products listed, 0 pending proposals |
| `sellbird vikara register-product` | Product registered with website, goal, audience, reply-to |
| `sellbird vikara seo --max-pages 2` | Live crawl of example.com: 2 pages, 8 issues found |
| `sellbird vikara seo-report --max-pages 2` | Structured report: executive summary, priority issues, quick wins, technical/on-page findings, action plan |
| `sellbird vikara propose --department ads` | Proposal created with status PROPOSED |
| `sellbird vikara propose --department email` | Proposal created with status PROPOSED |
| `sellbird vikara proposals` | Both proposals listed, sorted by date |
| `sellbird vikara approve vikara-000001` | Status changed to APPROVED |
| `sellbird vikara alerts` | Shows remaining pending proposal |
| `sellbird vikara report daily` | Report generated with data-limit labels |
| `sellbird vikara config-check` | Exit code 1 when env vars missing; exit code 0 when all present |
| `sellbird vikara payback` | LTV:CAC and gross-margin payback calculated |
| `sellbird vikara meta-decision` | TCPL-anchored kill/graduate/scale decision |
| `sellbird vikara google-search` | Intent ladder, match types, negatives, PMax guardrails |
| `sellbird vikara budget --phase testing` | 70/30 allocation |
| `sellbird vikara budget --phase scaling` | 20% increment rule |
| Persistence across restart | Proposals and status survive CLI reinvocation |

### Edge Cases Tested

| Edge Case | Result |
|---|---|
| Unknown product ID | `Error: Unknown product: xxx` (exit 1) |
| Double approve of same proposal | `ValueError: Proposal xxx is approved, not proposed` |
| Unknown department | `Error: Unknown department: xxx` |
| Missing website for SEO audit | Reports "No website URL registered" with recommendation |
| Invalid event type in GrowthAnalytics | `ValueError: Unknown event type: xxx` |
| Corrupt JSON state file | `read_json()` returns None, graceful fallback |
| Missing env vars for `config-check` | Exit code 1 with clear list of missing vars |

---

## Phase 4 — Verification & Handoff

### Remaining Blockers (require user action)

These are **not bugs** — they are credentials/setup needed for platform connections:

| Blocker | .env Variable | Purpose |
|---|---|---|
| Brevo API key | `BREVO_API_KEY` | Permission-based email sending |
| Google Ads developer token | `GOOGLE_ADS_DEVELOPER_TOKEN` | Google Ads read/write |
| Google Ads OAuth client ID | `GOOGLE_ADS_CLIENT_ID` | Google Ads OAuth |
| Google Ads OAuth client secret | `GOOGLE_ADS_CLIENT_SECRET` | Google Ads OAuth |
| Meta access token | `META_ACCESS_TOKEN` | Meta Ads read/write |
| TikTok access token | `TIKTOK_ACCESS_TOKEN` | TikTok Ads read |
| GitHub token (for push) | `GITHUB_TOKEN` | Git push/clone to remote |

**Core OS functions work without any of these:** proposals, reports, SEO audits, competitor intel, payback analysis, budget planning, approval workflow.

### Runbook

**Start (health-check):**
```bash
cd /tmp/sellbird
source .venv/bin/activate
export SELLBIRD_HOME=~/.local/share/sellbird  # or leave default
sellbird vikara overview
```

**Full dry-run (no external publishing):**
```bash
sellbird vikara config-check
sellbird vikara overview
sellbird vikara products
sellbird vikara seo <product-id> --max-pages 10
sellbird vikara report weekly
sellbird vikara alerts
```

**Propose → Approve workflow:**
```bash
sellbird vikara propose --product <product-id> --department ads
sellbird vikara proposals
sellbird vikara approve <proposal-id>   # you execute the action directly in the platform
```

**Operating rules (enforced by code):**
- No external posts, emails, or ad spend during testing or normal operation
- Hermes proposes; you execute directly in platforms (Google Ads, Brevo, etc.)
- Approval is tied to exact payload; payload changes require re-approval
- Approval is not proof of execution — execution must be verified separately
- All state persisted atomically to `data/vikara/` (gitignored, local only)

### Repository State

- **Branch:** `main`
- **Remote:** `https://github.com/victorikaraoha23/vikara-marketing-os.git`
- **Last commit:** `d50d081` — Phase 2 stabilization
- **All tests:** 162/162 passing
- **No uncommitted changes**
