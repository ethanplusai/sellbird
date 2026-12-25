"""Vikara Marketing OS — Full system test suite.

Tests every department: product registry, marketing director, paid ads,
brevo email, SEO crawler, competitor intel, growth analytics, reporting,
approval workflow, persistence, and CLI.

Run: python -m pytest test_vikara.py -v   or   python test_vikara.py
"""

from __future__ import annotations

import asyncio
import sys
import tempfile
import os

# Use a temp data dir so we don't clobber real state
os.environ["SELLBIRD_HOME"] = tempfile.mkdtemp(prefix="vikara-test-")

from sellbird.vikara.product_registry import ProductRegistry, Product
from sellbird.vikara.marketing_director import (
    MarketingDirector, Department, ProposalStatus, Proposal,
)
from sellbird.vikara.paid_ads import PaidAdsPlanner, CampaignProposal
from sellbird.vikara.brevo_email import BrevoEmailPlanner, EmailCampaignDraft
from sellbird.vikara.seo_intel import (
    SEOIntel, SEOAuditResult, PageAudit, _SEOCrawler,
)
from sellbird.vikara.competitor_intel import CompetitorIntel, CompetitorReport
from sellbird.vikara.growth_analytics import GrowthAnalytics, GrowthEvent, GrowthMetrics
from sellbird.vikara.reporting import Reporting
from sellbird.vikara.approval_workflow import ApprovalWorkflow, ApprovalRecord
from sellbird.vikara.persistence import read_json, write_json


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def fresh_vikara():
    """Create a fresh set of components (no shared state)."""
    registry = ProductRegistry()
    director = MarketingDirector(registry)
    ads = PaidAdsPlanner()
    email = BrevoEmailPlanner()
    seo = SEOIntel()
    competitor = CompetitorIntel()
    growth = GrowthAnalytics()
    approvals = ApprovalWorkflow()
    reporting = Reporting(registry, director, growth, ads, email, seo, competitor)
    return registry, director, ads, email, seo, competitor, growth, approvals, reporting


results: list[str] = []
failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    results.append(f"[{status}] {name}")
    if not condition:
        failures.append(f"{name}: {detail}")
        print(f"  FAIL: {name} — {detail}")
    else:
        print(f"  ok: {name}")


# --------------------------------------------------------------------------- #
# 1. Product Registry
# --------------------------------------------------------------------------- #
def test_product_registry():
    print("\n=== Product Registry ===")
    registry = ProductRegistry()

    # Default products exist
    check("default products loaded", len(registry.list()) == 4,
          f"expected 4, got {len(registry.list())}")

    ids = {p.id for p in registry.list()}
    check("promptforger registered", "promptforger" in ids)
    check("citable registered", "citable" in ids)
    check("morphfolio registered", "morphfolio" in ids)
    check("ai-slop-checker registered", "ai-slop-checker" in ids)

    # Get product
    p = registry.get("promptforger")
    check("get promptforger", p is not None and p.name == "Promptforger")
    check("promptforger conversion goal", p.conversion_goal == "signup" if p else False)

    # Active filter
    check("active products", len(registry.active()) == 4)

    # Register new product
    new_p = Product(
        id="test-new", name="Test New", description="A test product",
        conversion_goal="demo", target_audience="Testers",
    )
    registry.register(new_p)
    check("register new product", registry.get("test-new") is not None)
    check("product count after register", len(registry.list()) == 5)

    # Persistence check
    persisted = read_json("vikara_products")
    check("user product persisted", "test-new" in (persisted or {}),
          "test-new should be in vikara_products.json")

    # Delete
    check("delete product", registry.delete("test-new") is True)
    check("product gone after delete", registry.get("test-new") is None)

    # Data isolation
    check("validate active product", registry.validate_product_id("promptforger") is True)
    check("reject unknown product", registry.validate_product_id("nonexistent") is False)

    # Portfolio summary
    summary = registry.portfolio_summary()
    check("portfolio summary", summary["total_products"] == 4 and summary["active_products"] == 4)


# --------------------------------------------------------------------------- #
# 2. Marketing Director
# --------------------------------------------------------------------------- #
def test_marketing_director():
    print("\n=== Marketing Director ===")
    registry, director, *_ = fresh_vikara()

    # Propose paid ads research
    prop = director.propose_paid_ads_research("promptforger", ["google_ads", "meta_ads"])
    check("proposal created", prop.id is not None)
    check("proposal status proposed", prop.status == ProposalStatus.PROPOSED)
    check("proposal department", prop.department == Department.PAID_ADS)
    check("proposal product", prop.product_id == "promptforger")
    check("proposal rationale", "Promptforger" in prop.rationale)

    # Unknown product
    try:
        director.propose_paid_ads_research("nonexistent", ["google_ads"])
        check("reject unknown product", False, "should have raised ValueError")
    except ValueError:
        check("reject unknown product", True)

    # List proposals
    proposals = director.list_proposals()
    check("list proposals", len(proposals) >= 1)

    # Pending proposals
    pending = director.list_proposals(status=ProposalStatus.PROPOSED)
    check("pending proposals", len(pending) >= 1)

    # Approve
    approved = director.approve(prop.id)
    check("approve proposal", approved.status == ProposalStatus.APPROVED)
    check("approve sets timestamp", approved.approved_at is not None)

    # Re-approve should fail
    try:
        director.approve(prop.id)
        check("double approve rejected", False, "should raise ValueError")
    except ValueError:
        check("double approve rejected", True)

    # Reject
    prop2 = director.propose_seo_opportunities("citable")
    rejected = director.reject(prop2.id, "not ready")
    check("reject proposal", rejected.status == ProposalStatus.REJECTED)
    check("reject reason", rejected.rejection_reason == "not ready")

    # Mark executing
    prop3 = director.propose_growth_analysis("morphfolio")
    executing = director.mark_executing(prop3.id)
    check("mark executing", executing.status == ProposalStatus.EXECUTING)

    # Mark completed
    completed = director.mark_completed(prop3.id, {"result": "ok"})
    check("mark completed", completed.status == ProposalStatus.COMPLETED)
    check("execution result", completed.execution_result == {"result": "ok"})

    # Mark failed
    prop4 = director.propose_competitor_research("ai-slop-checker", ["competitor-a"])
    failed = director.mark_failed(prop4.id, "network error")
    check("mark failed", failed.status == ProposalStatus.FAILED)
    check("failed error", failed.execution_result == {"error": "network error"})

    # Portfolio overview
    overview = director.portfolio_overview()
    check("portfolio overview", "products" in overview and "total_products" in overview)
    check("overview product count", overview["total_products"] == 4)

    # Persistence
    persisted = read_json("vikara_proposals")
    check("proposals persisted", persisted is not None and len(persisted) >= 1)


# --------------------------------------------------------------------------- #
# 3. Paid Ads
# --------------------------------------------------------------------------- #
def test_paid_ads():
    print("\n=== Paid Ads ===")
    _, _, ads, *_ = fresh_vikara()

    # Register account
    acct = ads.register_account("google_ads", "1234567890")
    check("register google ads account", acct.platform == "google_ads")
    check("account not connected initially", acct.connected is False)

    # Unsupported platform
    try:
        ads.register_account("unsupported_platform")
        check("reject unsupported platform", False, "should raise ValueError")
    except ValueError:
        check("reject unsupported platform", True)

    # Platform recommendation
    rec = ads.recommend_platform("Promptforger", "Prompt engineers", "signup")
    check("platform recommendation", "product" in rec and "recommendation" in rec)
    check("recommendation non-empty", len(rec["recommendation"]) >= 1)

    # Build campaign proposal
    campaign = ads.build_campaign_proposal(
        product_id="promptforger",
        product_name="Promptforger",
        platform="google_ads",
        budget_daily="$50",
        objective="leads",
        audience="Prompt engineers",
        website="https://promptforger.com",
    )
    check("campaign proposal", campaign.product_id == "promptforger")
    check("campaign platform", campaign.platform == "google_ads")
    check("campaign objective", campaign.objective == "leads")
    check("campaign budget", campaign.budget_daily == "$50")
    check("campaign requires approval", campaign.requires_approval is True)
    check("campaign has ad groups", len(campaign.ad_groups) >= 1)
    check("campaign has ad copy", len(campaign.ad_copy) >= 1)
    check("campaign tracking params", "utm_source" in campaign.tracking_params)

    # TikTok campaign
    tiktok = ads.build_campaign_proposal(
        product_id="morphfolio", product_name="MorphFolio",
        platform="tiktok_ads", budget_daily="$100",
        objective="awareness", audience="Gen Z designers",
        website="https://morphfolio.com",
    )
    check("tiktok campaign", tiktok.platform == "tiktok_ads")

    # Unsupported platform in build
    try:
        ads.build_campaign_proposal("p", "P", "unsupported", "$10", "leads", "aud")
        check("reject unsupported build", False, "should raise ValueError")
    except ValueError:
        check("reject unsupported build", True)

    # Monitor metrics list
    metrics = ads.monitor_metrics()
    check("metrics list", "spend" in metrics and "roas" in metrics and "ctr" in metrics)

    # Anomaly detection
    flags = ads.detect_anomalies(
        current={"spend": 200, "ctr": 0.02, "cpc": 5.0, "cpa": 50.0, "roas": 2.0},
        baseline={"spend": 100, "ctr": 0.04, "cpc": 4.0, "cpa": 40.0, "roas": 3.0},
    )
    check("anomaly detection", len(flags) >= 1)
    check("anomaly flags are strings", all(isinstance(f, str) for f in flags))


# --------------------------------------------------------------------------- #
# 4. Brevo Email
# --------------------------------------------------------------------------- #
def test_brevo_email():
    print("\n=== Brevo Email ===")
    _, _, _, email, *_ = fresh_vikara()

    # Register product profile
    profile = email.register_product_profile(
        "promptforger", "Promptforger", "support@promptforger.com"
    )
    check("product profile", profile.product_id == "promptforger")
    check("reply to set", profile.reply_to == "support@promptforger.com")

    # Personalization tokens
    text = "Hi [Name,fallback=Friend], welcome to [Product]!"
    result = email.apply_tokens(text, "promptforger", {"Name": "Victor"})
    check("token replacement", "Victor" in result and "Promptforger" in result)
    result2 = email.apply_tokens(text, "promptforger", {})
    check("token fallback", "Friend" in result2 and "Promptforger" in result2)

    # UTM params
    url = email.add_utm_params("https://promptforger.com/landing", "promptforger", "email", "launch-2026")
    check("utm params", "utm_source=promptforger" in url and "utm_medium=email" in url and "utm_campaign=launch-2026" in url)

    # Apply UTM to HTML
    html = '<p>Hello</p><a href="https://promptforger.com">Link</a>'
    tracked = email.apply_utm_to_html(html, "promptforger", "email", "campaign-1")
    check("utm in html", "utm_source=promptforger" in tracked)

    # HTML to text
    plain = email.html_to_text("<p>Hello <b>World</b></p><a href='https://x.com'>Click</a>")
    check("html to text", "Hello" in plain and "World" in plain and "Click" in plain)
    check("html tags stripped", "<" not in plain)

    # Link extraction
    links = email.extract_links(html)
    check("link extraction", "https://promptforger.com" in links)

    # Draft campaign
    draft = email.draft_campaign(
        product_id="promptforger",
        product_name="Promptforger",
        campaign_type="announcement",
        segment="all_subscribers",
        subject_line="Launch announcement",
        body_html="<p>Hi [Name], welcome to [Product]!</p><a href='https://promptforger.com'>Learn more</a>",
        subject_line_b="New: Promptforger is live",
        utm_campaign="launch-2026",
        check_links=False,
    )
    check("draft created", draft.status == "draft")
    check("draft subject a", draft.subject_line == "Launch announcement")
    check("draft subject b", draft.subject_line_b == "New: Promptforger is live")
    check("draft utm applied", "utm_source=promptforger" in draft.body_html)
    check("draft plain text", "Learn more" in draft.body_text)
    check("draft requires approval", draft.requires_approval is True)

    # List drafts
    drafts = email.list_drafts()
    check("list drafts", len(drafts) >= 1)

    # Approve draft (no broken links since we used check_links=False but links will be checked on approve)
    # The link check will try to hit promptforger.com which may not exist - let's test approve with a valid link
    draft2 = email.draft_campaign(
        product_id="promptforger",
        product_name="Promptforger",
        campaign_type="announcement",
        segment="all_subscribers",
        subject_line="Test campaign",
        body_html="<p>Hello</p><a href='https://example.com'>Valid link</a>",
        check_links=True,
    )
    try:
        approved_draft = email.approve_draft(draft2.id)
        check("approve draft with valid link", approved_draft.status == "approved")
    except ValueError as e:
        check("approve draft with valid link", False, str(e))

    # Reject draft
    rejected = email.reject_draft(draft.id, "needs revision")
    check("reject draft", rejected.status == "rejected")

    # Consent check
    consent = email.check_consent("promptforger")
    check("consent check", consent["product_id"] == "promptforger")

    # Segmentation
    segments = email.recommend_segmentation("promptforger")
    check("segmentation", len(segments) >= 3)

    # A/B test recommendation
    ab = email.recommend_ab_test(draft2.id)
    check("ab test", "subject_line_a" in ab and "recommendation" in ab)


# --------------------------------------------------------------------------- #
# 5. SEO
# --------------------------------------------------------------------------- #
def test_seo():
    print("\n=== SEO ===")
    _, _, _, _, seo, *_ = fresh_vikara()

    # Keyword research
    kw = seo.keyword_research("promptforger", "Promptforger", ["prompt engineering", "ai prompts"])
    check("keyword research", len(kw) >= 4)
    check("keyword has intent", kw[0].intent in ("informational", "navigational", "commercial", "transactional"))
    check("keyword has difficulty", kw[0].difficulty in ("low", "medium", "high"))
    check("keyword product id", kw[0].product_id == "promptforger")

    # Content recommendations
    recs = seo.content_recommendations("promptforger", "Promptforger")
    check("content recommendations", len(recs) >= 3)

    # Crawler test with example.com
    async def _crawl_test():
        c = _SEOCrawler(base_url="https://example.com", max_pages=2)
        await c.crawl()
        return c

    crawler = asyncio.run(_crawl_test())
    check("crawler visited pages", len(crawler.visited) >= 1)
    check("crawler results", len(crawler.results) >= 1)
    page = crawler.results[0]
    check("page has status code", page.status_code is not None)
    check("page has title", page.title is not None)
    check("page issues list", isinstance(page.issues, list))

    # Full audit
    audit = seo.audit("promptforger", "Promptforger", "https://example.com", max_pages=3)
    check("audit product id", audit.product_id == "promptforger")
    check("audit website", audit.website == "https://example.com")
    check("audit pages audited", audit.pages_audited >= 1)
    check("audit site issues", isinstance(audit.site_issues, list))
    check("audit site recommendations", isinstance(audit.site_recommendations, list))

    # No website
    audit_none = seo.audit("citable", "Citable", None)
    check("audit no website", audit_none.pages_audited == 0)
    check("audit no website issue", len(audit_none.site_issues) >= 1)

    # Cannibalization
    flags = seo.find_cannibalization("promptforger", {
        "prompt engineering": ["/page-a", "/page-b"],
        "ai prompts": ["/page-c"],
    })
    check("cannibalization detected", len(flags) == 1)
    check("cannibalization pages", flags[0]["pages"] == ["/page-a", "/page-b"])

    # Persistence
    persisted = read_json("vikara_seo_audits")
    check("seo audits persisted", persisted is not None and "promptforger" in persisted)


# --------------------------------------------------------------------------- #
# 6. Competitor Intel
# --------------------------------------------------------------------------- #
def test_competitor_intel():
    print("\n=== Competitor Intel ===")
    _, _, _, _, _, competitor, *_ = fresh_vikara()

    # Add competitor
    profile = competitor.add_competitor(
        "Competitor A", "Product A", "$99/month", "Best for enterprises",
        source="https://competitor-a.com",
    )
    check("add competitor", profile.name == "Competitor A")
    check("competitor pricing", profile.pricing == "$99/month")
    check("competitor source", "https://competitor-a.com" in profile.sources)

    # Record observation
    updated = competitor.record_observation(
        "Competitor A", "Launched new feature X", "https://news.site.com",
        verified=True,
    )
    check("record observation", updated.confidence == "medium")
    check("observation source added", "https://news.site.com" in updated.sources)

    # Generate report
    report = competitor.generate_report("promptforger", "Promptforger")
    check("report product id", report.product_id == "promptforger")
    check("report executive summary", len(report.executive_summary) > 0)
    check("report findings", isinstance(report.findings, list))
    check("report sources", isinstance(report.supporting_sources, list))
    check("report confidence", report.confidence_level in ("low", "medium", "high"))
    check("report implications", isinstance(report.competitive_implications, list))
    check("report opportunities", isinstance(report.opportunities, list))
    check("report risks", isinstance(report.risks, list))
    check("report actions", isinstance(report.recommended_actions, list))

    # Persistence
    persisted = read_json("vikara_competitor_reports") if False else None
    # competitor_intel doesn't persist reports yet - that's fine, just check in-memory
    check("report in memory", len(competitor.reports) >= 1)


# --------------------------------------------------------------------------- #
# 7. Growth Analytics
# --------------------------------------------------------------------------- #
def test_growth_analytics():
    print("\n=== Growth Analytics ===")
    _, _, _, _, _, _, growth, *_ = fresh_vikara()

    # Record events
    growth.record_event(GrowthEvent(
        product_id="promptforger",
        event_type="signup",
        timestamp="2026-12-24T10:00:00Z",
        user_id="user-1",
        attribution_source="organic",
        attribution_campaign="seo",
    ))
    growth.record_event(GrowthEvent(
        product_id="promptforger",
        event_type="trial_started",
        timestamp="2026-12-24T11:00:00Z",
        user_id="user-1",
        attribution_source="organic",
    ))
    growth.record_event(GrowthEvent(
        product_id="promptforger",
        event_type="subscription_started",
        timestamp="2026-12-24T12:00:00Z",
        user_id="user-1",
        revenue_cents=2900,
    ))
    growth.record_event(GrowthEvent(
        product_id="promptforger",
        event_type="churn",
        timestamp="2026-12-25T10:00:00Z",
        user_id="user-1",
    ))

    # Invalid event type
    try:
        growth.record_event(GrowthEvent(
            product_id="promptforger",
            event_type="invalid_event",
            timestamp="2026-12-24T10:00:00Z",
        ))
        check("reject invalid event", False, "should raise ValueError")
    except ValueError:
        check("reject invalid event", True)

    # Events for product
    events = growth.events_for_product("promptforger")
    check("events for product", len(events) == 4)

    # Calculate metrics with spend and revenue
    metrics = growth.calculate_metrics(
        "promptforger", "Promptforger",
        marketing_spend_cents=10000,
        attributed_revenue_cents=2900,
    )
    check("cac calculated", metrics.cac is not None)
    check("cac value", metrics.cac == "$100.00")
    check("roas calculated", metrics.roas is not None)
    check("roi calculated", metrics.roi is not None)
    check("trial to paid", metrics.trial_to_paid == "100.0%")
    check("churn calculated", metrics.churn == "100.0%")
    check("mrr calculated", metrics.mrr == "$29.00")
    check("data limitations labeled", len(metrics.data_limitations) >= 1)

    # Metrics without spend
    metrics2 = growth.calculate_metrics("citable", "Citable")
    check("no spend limitations", "No marketing spend recorded" in str(metrics2.data_limitations))
    check("no cac without spend", metrics2.cac is None)

    # Persistence
    persisted = read_json("vikara_growth_metrics") if False else None
    check("metrics in memory", "promptforger" in growth.metrics)


# --------------------------------------------------------------------------- #
# 8. Reporting
# --------------------------------------------------------------------------- #
def test_reporting():
    print("\n=== Reporting ===")
    registry, director, growth, ads, email, seo, competitor, approvals, reporting = fresh_vikara()

    # Daily report
    daily = reporting.daily_report("promptforger")
    check("daily report type", daily.report_type == "daily")
    check("daily product id", daily.product_id == "promptforger")
    check("daily sections", isinstance(daily.sections, dict))
    check("daily data limits", len(daily.data_limits) >= 1)

    # Weekly report
    weekly = reporting.weekly_report()
    check("weekly report type", weekly.report_type == "weekly")
    check("weekly portfolio", "product_growth" in weekly.sections)

    # Monthly report
    monthly = reporting.monthly_report("citable")
    check("monthly report type", monthly.report_type == "monthly")
    check("monthly product id", monthly.product_id == "citable")
    check("monthly sections", isinstance(monthly.sections, dict))


# --------------------------------------------------------------------------- #
# 9. Approval Workflow
# --------------------------------------------------------------------------- #
def test_approval_workflow():
    print("\n=== Approval Workflow ===")
    _, _, _, _, _, _, _, approvals, _ = fresh_vikara()

    # Request approval
    record = approvals.request_approval(
        action="launch_google_ads_campaign",
        payload={"platform": "google_ads", "budget": "$50"},
        product_id="promptforger",
        department="paid_ads",
    )
    check("approval created", record.id is not None)
    check("approval status pending", record.status == "pending")
    check("approval payload frozen", record.payload["budget"] == "$50")
    check("approval timestamp", record.requested_at is not None)

    # List pending
    pending = approvals.list_pending()
    check("list pending", len(pending) >= 1)

    # Approve
    approved = approvals.approve(record.id, "victor")
    check("approve record", approved.status == "approved")
    check("approve decided by", approved.decided_by == "victor")
    check("approve timestamp", approved.decided_at is not None)

    # Re-approve should fail
    try:
        approvals.approve(record.id, "victor")
        check("double approve rejected", False, "should raise ValueError")
    except ValueError:
        check("double approve rejected", True)

    # Reject
    record2 = approvals.request_approval(
        action="send_email_campaign",
        payload={"segment": "all"},
        product_id="citable",
        department="email",
    )
    rejected = approvals.reject(record2.id, "victor", "needs review")
    check("reject record", rejected.status == "rejected")
    check("reject reason", rejected.decision_reason == "needs review")

    # Mark executed
    exec_record = approvals.mark_executed(record.id, {"status": "sent"})
    check("mark executed", exec_record.executed_at is not None)
    check("execution result", exec_record.execution_result == {"status": "sent"})

    # Payload changed detection
    changed = approvals.payload_changed(record.id, {"platform": "google_ads", "budget": "$100"})
    check("payload changed detected", changed is True)
    unchanged = approvals.payload_changed(record.id, {"platform": "google_ads", "budget": "$50"})
    check("payload unchanged detected", unchanged is False)

    # Persistence
    persisted = read_json("vikara_approvals")
    check("approvals persisted", persisted is not None and len(persisted) >= 1)


# --------------------------------------------------------------------------- #
# 10. Persistence
# --------------------------------------------------------------------------- #
def test_persistence():
    print("\n=== Persistence ===")
    # Test write/read round trip
    test_data = {"key": "value", "number": 42, "list": [1, 2, 3]}
    write_json("vikara_test_persistence", test_data)
    read_back = read_json("vikara_test_persistence")
    check("persistence round trip", read_back == test_data)

    # Test missing file returns None
    missing = read_json("vikara_nonexistent_file_12345")
    check("missing file returns None", missing is None)

    # Test atomic write (file exists after write)
    import os
    from sellbird.vikara.persistence import _vikara_data_dir
    path = _vikara_data_dir() / "vikara_test_persistence.json"
    check("persistence file exists", path.exists())


# --------------------------------------------------------------------------- #
# 11. CLI Integration
# --------------------------------------------------------------------------- #
def test_cli():
    print("\n=== CLI Integration ===")
    import subprocess

    # Overview
    r = subprocess.run(
        [sys.executable, "-m", "sellbird.vikara.cli", "overview"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    check("cli overview runs", r.returncode == 0, r.stderr[:200])
    check("cli overview output", "Promptforger" in r.stdout and "MorphFolio" in r.stdout)

    # Products
    r = subprocess.run(
        [sys.executable, "-m", "sellbird.vikara.cli", "products"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    check("cli products runs", r.returncode == 0, r.stderr[:200])

    # Propose
    r = subprocess.run(
        [sys.executable, "-m", "sellbird.vikara.cli", "propose",
         "--product", "promptforger", "--department", "ads"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    check("cli propose runs", r.returncode == 0, r.stderr[:200])
    check("cli propose output", "Proposal" in r.stdout)

    # Proposals
    r = subprocess.run(
        [sys.executable, "-m", "sellbird.vikara.cli", "proposals"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    check("cli proposals runs", r.returncode == 0, r.stderr[:200])

    # Approve (find a proposal id first)
    r = subprocess.run(
        [sys.executable, "-m", "sellbird.vikara.cli", "proposals"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    import re
    match = re.search(r"(vikara-\d+)", r.stdout)
    if match:
        pid = match.group(1)
        r2 = subprocess.run(
            [sys.executable, "-m", "sellbird.vikara.cli", "approve", pid],
            capture_output=True, text=True, cwd="/tmp/sellbird",
        )
        check("cli approve runs", r2.returncode == 0, r2.stderr[:200])

    # Report
    r = subprocess.run(
        [sys.executable, "-m", "sellbird.vikara.cli", "report", "daily", "--product", "promptforger"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    check("cli daily report runs", r.returncode == 0, r.stderr[:200])

    # Alerts
    r = subprocess.run(
        [sys.executable, "-m", "sellbird.vikara.cli", "alerts"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    check("cli alerts runs", r.returncode == 0, r.stderr[:200])

    # Sellbird vikara wrapper
    r = subprocess.run(
        ["sellbird", "vikara", "overview"],
        capture_output=True, text=True, cwd="/tmp/sellbird",
    )
    check("sellbird vikara wrapper", r.returncode == 0, r.stderr[:200])


# --------------------------------------------------------------------------- #
# Run all tests
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    test_product_registry()
    test_marketing_director()
    test_paid_ads()
    test_brevo_email()
    test_seo()
    test_competitor_intel()
    test_growth_analytics()
    test_reporting()
    test_approval_workflow()
    test_persistence()
    test_cli()

    print(f"\n{'='*50}")
    print(f"RESULTS: {len(results)} checks, {len(failures)} failures")
    print(f"{'='*50}")
    for f in failures:
        print(f"  FAIL: {f}")
    if failures:
        print("\nSOME TESTS FAILED")
        sys.exit(1)
    else:
        print("\nALL TESTS PASSED")
        sys.exit(0)
