"""Vikara Marketing OS — CLI commands.

Extends the Sellbird CLI with `vikara` subcommands:

    vikara overview          — portfolio-wide marketing overview
    vikara products          — list/register products
    vikara propose           — propose a marketing action
    vikara proposals         — list pending/resolved proposals
    vikara approve <id>      — approve a proposal
    vikara reject <id>       — reject a proposal
    vikara daily             — daily report
    vikara weekly            — weekly report
    vikara monthly           — monthly report
    vikara ads <product>     — research paid ads opportunities
    vikara email <product>   — draft permission email campaign
    vikara seo <product>     — SEO opportunities
    vikara competitors <product> — competitor research
    vikara growth <product>  — growth metrics
    vikara alerts            — pending alerts and approvals
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from dotenv import load_dotenv

# Load .env so keys stored there (e.g. BREVO_API_KEY) are available to all commands.
load_dotenv()

from sellbird.vikara.product_registry import ProductRegistry, Product
from sellbird.vikara.marketing_director import (
    MarketingDirector, Department, ProposalStatus,
)
from sellbird.vikara.paid_ads import PaidAdsPlanner
from sellbird.vikara.brevo_email import BrevoEmailPlanner
from sellbird.vikara.seo_intel import SEOIntel, SEOAuditFramework
from sellbird.vikara.competitor_intel import CompetitorIntel
from sellbird.vikara.growth_analytics import GrowthAnalytics
from sellbird.vikara.reporting import Reporting
from sellbird.vikara.approval_workflow import ApprovalWorkflow


class VikaraApp:
    """Wires together all Vikara Marketing OS components."""

    def __init__(self, state_manager=None):
        self.registry = ProductRegistry(state_manager)
        self.director = MarketingDirector(self.registry, state_manager)
        self.ads = PaidAdsPlanner()
        self.email = BrevoEmailPlanner()
        self.seo = SEOIntel()
        self.seo_framework = SEOAuditFramework()
        self.competitor = CompetitorIntel()
        self.growth = GrowthAnalytics()
        self.approvals = ApprovalWorkflow(state_manager)
        self.reporting = Reporting(
            self.registry, self.director, self.growth,
            self.ads, self.email, self.seo, self.competitor,
        )
        # Register product profiles for email
        for p in self.registry.list():
            self.email.register_product_profile(p.id, p.name, p.reply_to_email)

    # ---------------------------------------------------------------- #
    # Commands
    # ---------------------------------------------------------------- #
    def cmd_overview(self, _args: argparse.Namespace) -> int:
        overview = self.director.portfolio_overview()
        print("\nVikara Marketing OS — Portfolio Overview\n")
        print(f"Products: {overview['total_products']}")
        for name in overview["products"]:
            print(f"  - {name}")
        print(f"Pending proposals: {overview['pending_proposals']}")
        for dept, count in overview["pending_by_department"].items():
            if count:
                print(f"  {dept}: {count} awaiting approval")
        print(f"\n{overview['recommendation']}\n")
        return 0

    def cmd_products(self, args: argparse.Namespace) -> int:
        products = self.registry.list()
        if not products:
            print("No products registered.")
            return 0
        print("\nRegistered Products\n")
        for p in products:
            print(f"  {p.id} — {p.name}")
            print(f"    Goal: {p.conversion_goal} | Audience: {p.target_audience}")
            print(f"    Website: {p.website or 'not set'}")
            print(f"    Channels: {', '.join(p.acquisition_channels)}")
            print()
        return 0

    def cmd_register_product(self, args: argparse.Namespace) -> int:
        if not args.id or not args.id.strip():
            print("Error: --id is required and cannot be empty.")
            return 1
        if not args.name or not args.name.strip():
            print("Error: --name is required and cannot be empty.")
            return 1
        product = Product(
            id=args.id,
            name=args.name,
            description=args.description,
            website=args.website,
            conversion_goal=args.goal,
            target_audience=args.audience,
            reply_to_email=args.reply_to,
        )
        self.registry.register(product)
        self.email.register_product_profile(
            args.id, args.name, args.reply_to
        )
        print(f"Registered product: {args.name} ({args.id})")
        return 0

    def cmd_propose(self, args: argparse.Namespace) -> int:
        """Propose a marketing action. Requires product + department."""
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1

        if args.department == "ads":
            proposal = self.director.propose_paid_ads_research(
                args.product, ["google_ads", "meta_ads", "tiktok_ads"]
            )
        elif args.department == "email":
            proposal = self.director.propose_email_campaign(
                args.product, "announcement", "all_subscribers",
                f"Update about {product.name}",
                f"Here's what's new with {product.name}.",
            )
        elif args.department == "seo":
            proposal = self.director.propose_seo_opportunities(args.product)
        elif args.department == "competitors":
            proposal = self.director.propose_competitor_research(
                args.product, product.competitors or []
            )
        elif args.department == "growth":
            proposal = self.director.propose_growth_analysis(args.product)
        else:
            print(f"Unknown department: {args.department}")
            return 1

        print(f"\nProposal {proposal.id} — {proposal.action}")
        print(f"  Product: {product.name}")
        print(f"  Department: {proposal.department.value}")
        print(f"  Status: {proposal.status.value}")
        print(f"  Rationale: {proposal.rationale}")
        print(f"  Impact: {proposal.estimated_impact}")
        print(f"  Confidence: {proposal.confidence} | Risk: {proposal.risk}")
        print(f"\nReview with: vikara proposals")
        print(f"Approve with: vikara approve {proposal.id}")
        return 0

    def cmd_proposals(self, args: argparse.Namespace) -> int:
        status = None
        if args.status:
            try:
                status = ProposalStatus(args.status)
            except ValueError:
                print(f"Invalid status: {args.status}")
                return 1
        proposals = self.director.list_proposals(status=status)
        if not proposals:
            print("No proposals.")
            return 0
        print("\nProposals\n")
        for p in proposals:
            product = self.registry.get(p.product_id)
            pname = product.name if product else p.product_id
            print(f"  {p.id} [{p.status.value}] {p.department.value} — {pname}")
            print(f"    Action: {p.action}")
            print(f"    Rationale: {p.rationale}")
            print(f"    Impact: {p.estimated_impact}")
            print(f"    Confidence: {p.confidence} | Risk: {p.risk}")
            if p.rejection_reason:
                print(f"    Rejection: {p.rejection_reason}")
            print()
        return 0

    def cmd_approve(self, args: argparse.Namespace) -> int:
        try:
            p = self.director.approve(args.id)
        except (KeyError, ValueError) as e:
            print(f"Error: {e}")
            return 1
        print(f"Approved proposal {p.id} — {p.action}")
        print(f"  Product: {p.product_id}")
        print(f"  Execution is separate — you execute the approved action directly.")
        return 0

    def cmd_reject(self, args: argparse.Namespace) -> int:
        try:
            p = self.director.reject(args.id, args.reason or "")
        except KeyError as e:
            print(f"Error: {e}")
            return 1
        print(f"Rejected proposal {p.id} — {p.action}")
        if args.reason:
            print(f"  Reason: {args.reason}")
        return 0

    def cmd_report(self, args: argparse.Namespace) -> int:
        product_id = args.product
        if args.type == "daily":
            report = self.reporting.daily_report(product_id)
        elif args.type == "weekly":
            report = self.reporting.weekly_report(product_id)
        elif args.type == "monthly":
            report = self.reporting.monthly_report(product_id)
        else:
            print(f"Unknown report type: {args.type}")
            return 1

        print(f"\nVikara Marketing OS — {args.type.upper()} Report")
        print(f"Generated: {report.generated_at}")
        if product_id:
            product = self.registry.get(product_id)
            print(f"Product: {product.name if product else product_id}")
        print()
        for key, value in report.sections.items():
            label = key.replace("_", " ").title()
            print(f"  {label}:")
            if isinstance(value, list):
                for v in value:
                    print(f"    - {v}")
            elif isinstance(value, dict):
                for k, v in value.items():
                    print(f"    {k}: {v}")
            else:
                print(f"    {value}")
        if report.data_limits:
            print("\n  Data limits:")
            for l in report.data_limits:
                print(f"    - {l}")
        print()
        return 0

    def cmd_ads(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        rec = self.ads.recommend_platform(
            product.name, product.target_audience or "", product.conversion_goal or ""
        )
        print(f"\nPaid Ads Recommendation — {product.name}\n")
        for r in rec["recommendation"]:
            print(f"  - {r}")
        print(f"\n  Note: {rec['note']}")
        print(f"\n  Propose a campaign with: vikara propose --product {args.product} --department ads")
        return 0

    def cmd_email(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        profile = self.email.check_consent(args.product)
        print(f"\nEmail Marketing — {product.name}\n")
        print(f"  Consent status: {profile['consent_status']}")
        print(f"  Suppression count: {profile['suppression_count']}")
        print(f"  Reply-to: {product.reply_to_email or 'not set'}")
        print(f"  Central sender: Vikara Marketing <campaigns@vikara.com>")
        print(f"\n  Draft a campaign with: vikara propose --product {args.product} --department email")
        return 0

    def cmd_seo(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        audit = self.seo.audit(args.product, product.name, product.website, max_pages=args.max_pages)
        print(f"\nSEO Audit — {product.name}\n")
        print(f"  Website: {audit.website or 'not set'}")
        print(f"  Pages audited: {audit.pages_audited}")
        print(f"  Pages with issues: {audit.pages_with_issues}")
        print(f"  Total issues: {audit.total_issues}")
        if audit.site_issues:
            print("  Site issues:")
            for i in audit.site_issues:
                print(f"    - {i}")
        if audit.site_recommendations:
            print("  Recommendations:")
            for r in audit.site_recommendations:
                print(f"    - {r}")
        # Show worst pages
        bad_pages = sorted(audit.page_results, key=lambda p: len(p.issues), reverse=True)[:3]
        if bad_pages and bad_pages[0].issues:
            print("  Pages needing most attention:")
            for p in bad_pages:
                if p.issues:
                    print(f"    - {p.url}: {len(p.issues)} issue(s)")
                    for issue in p.issues[:2]:
                        print(f"        * {issue}")
        print(f"\n  Research opportunities with: vikara propose --product {args.product} --department seo")
        return 0

    def cmd_seo_report(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        crawl = self.seo.audit(args.product, product.name, product.website, max_pages=args.max_pages)
        report = self.seo_framework.build_report(args.product, product.name, product.website, crawl)
        print(f"\nSEO Audit Report — {product.name}")
        print(f"  Website: {report.website or 'not set'}")
        print(f"  Generated: {report.generated_at}")
        print(f"\n  Executive Summary: {report.executive_summary}")
        if report.top_priority_issues:
            print("\n  Top Priority Issues:")
            for i in report.top_priority_issues:
                print(f"    - {i}")
        if report.quick_wins:
            print("\n  Quick Wins:")
            for w in report.quick_wins:
                print(f"    - {w}")
        if report.technical_findings:
            print("\n  Technical Findings:")
            for f in report.technical_findings:
                print(f"    [{f.priority}] {f.issue} (impact: {f.impact})")
                print(f"        Evidence: {f.evidence}")
                print(f"        Fix: {f.fix}")
        if report.on_page_findings:
            print("\n  On-Page Findings:")
            for f in report.on_page_findings:
                print(f"    [{f.priority}] {f.issue} (impact: {f.impact})")
                print(f"        Evidence: {f.evidence}")
                print(f"        Fix: {f.fix}")
        print("\n  Prioritized Action Plan:")
        for step in report.prioritized_action_plan:
            print(f"    - {step}")
        print(f"\n  Schema limitation: {self.seo_framework.SCHEMA_LIMITATION_NOTE}")
        return 0

    def cmd_payback(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        analysis = self.ads.calculate_payback(
            args.product, product.name,
            ltv=args.ltv, cac=args.cac,
            gross_margin=args.gross_margin,
            monthly_revenue=args.monthly_revenue,
            monthly_spend=args.monthly_spend,
        )
        print(f"\nPayback Analysis — {product.name}")
        print(f"  LTV: {analysis.ltv or 'not set'}")
        print(f"  CAC: {analysis.cac or 'not set'}")
        print(f"  LTV:CAC: {analysis.ltv_cac_ratio or 'not calculable'}")
        print(f"  Gross-margin payback: {analysis.gross_margin_payback_months or 'not calculable'} months")
        print(f"  Cohort recovery target: {analysis.cohort_recovery_target}")
        print(f"  Note: {analysis.note}")
        return 0

    def cmd_meta_decision(self, args: argparse.Namespace) -> int:
        decision = self.ads.meta_decision(
            args.campaign_id, args.tcpl, args.current_cpa,
            args.ad_count, args.fatigue,
        )
        print(f"\nMeta Ads Decision — {decision.campaign_id}")
        print(f"  TCPL: ${decision.tcpl or 'not set'}")
        print(f"  Current CPA: ${decision.current_cpa or 'not set'}")
        print(f"  Action: {decision.action.upper()}")
        print(f"  Reason: {decision.reason}")
        print(f"  Fatigue band: {decision.fatigue_band}")
        print(f"  Ad count ceiling: {decision.ad_count_ceiling}")
        print(f"  Rule: Never increase budget >20% at a time; wait 3-5 days between increases.")
        return 0

    def cmd_google_search(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        rec = self.ads.google_search_recommendations(product.name, product.target_audience or "")
        print(f"\nGoogle Search Ads — {product.name}")
        print(f"  Intent ladder:")
        for item in rec.intent_ladder:
            print(f"    - {item}")
        print(f"  Match type gates:")
        for mt, rule in rec.match_type_gates.items():
            print(f"    {mt}: {rule}")
        print(f"  Negative keywords: {', '.join(rec.negative_keywords)}")
        print(f"  PMax guardrails:")
        for g in rec.pmax_guardrails:
            print(f"    - {g}")
        print(f"  Structure: {rec.structure}")
        return 0

    def cmd_budget(self, args: argparse.Namespace) -> int:
        plan = self.ads.budget_allocation_plan(args.total, args.phase)
        print(f"\nBudget Allocation — {plan['phase']} phase")
        print(f"  Total monthly budget: ${plan.get('total_budget', args.total):,.2f}")
        if plan['phase'] == 'testing':
            print(f"  Safe campaigns: ${plan['safe_campaigns']:,.2f} (70%)")
            print(f"  Testing campaigns: ${plan['testing_campaigns']:,.2f} (30%)")
        print(f"  Rule: {plan['rule']}")
        if plan['phase'] == 'scaling':
            print(f"  Max single increase: {plan['max_single_increase_pct']}%")
            print(f"  Min days between increases: {plan['min_days_between_increases']}")
        return 0

    def cmd_competitors(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        report = self.competitor.generate_report(args.product, product.name)
        print(f"\nCompetitor Intelligence — {product.name}\n")
        print(f"  Executive summary: {report.executive_summary}")
        print("  Findings:")
        for f in report.findings:
            print(f"    - {f}")
        print("  Recommended actions:")
        for a in report.recommended_actions:
            print(f"    - {a}")
        print(f"\n  Research competitors with: vikara propose --product {args.product} --department competitors")
        return 0

    def cmd_growth(self, args: argparse.Namespace) -> int:
        product = self.registry.get(args.product)
        if not product:
            print(f"Unknown product: {args.product}")
            return 1
        metrics = self.growth.calculate_metrics(args.product, product.name)
        print(f"\nGrowth Metrics — {product.name}\n")
        for field_name in (
            "cac", "ltv", "ltv_cac_ratio", "roas", "roi", "mrr", "arr",
            "trial_to_paid", "churn", "revenue_per_customer",
            "cost_per_acquisition", "marketing_spend_pct_of_revenue",
        ):
            value = getattr(metrics, field_name)
            if value:
                print(f"  {field_name}: {value}")
        if metrics.data_limitations:
            print("  Data limitations:")
            for l in metrics.data_limitations:
                print(f"    - {l}")
        print(f"\n  Record growth events via product backend webhooks.")
        return 0

    def cmd_alerts(self, _args: argparse.Namespace) -> int:
        pending = self.approvals.list_pending()
        proposals = self.director.list_proposals(status=ProposalStatus.PROPOSED)
        print("\nVikara Marketing OS — Alerts and Approvals\n")
        if not pending and not proposals:
            print("  No pending approvals or proposals.")
        for p in proposals:
            product = self.registry.get(p.product_id)
            pname = product.name if product else p.product_id
            print(f"  Proposal {p.id} — {p.department.value} — {pname}")
            print(f"    Action: {p.action}")
            print(f"    Rationale: {p.rationale}")
            print(f"    Approve: vikara approve {p.id}")
            print(f"    Reject:  vikara reject {p.id} <reason>")
            print()
        return 0

    def cmd_config_check(self, _args: argparse.Namespace) -> int:
        """Validate environment and configuration. Fast-fail with clear
        messages if required keys are missing."""
        print("\nVikara Marketing OS — Configuration Check\n")

        # Required env vars for platform connections (partial autonomy)
        required_for_connect = {
            "BREVO_API_KEY": "Brevo permission-based email",
            "GOOGLE_ADS_DEVELOPER_TOKEN": "Google Ads API",
            "GOOGLE_ADS_CLIENT_ID": "Google Ads OAuth",
            "GOOGLE_ADS_CLIENT_SECRET": "Google Ads OAuth",
            "META_ACCESS_TOKEN": "Meta Ads API",
            "TIKTOK_ACCESS_TOKEN": "TikTok Ads API",
        }

        # Optional but recommended
        optional = {
            "SELLBIRD_HOME": "Vikara data directory override",
            "GITHUB_TOKEN": "GitHub push/clone",
        }

        missing_required = []
        present = []

        for var, desc in required_for_connect.items():
            val = os.environ.get(var)
            if val:
                present.append(f"  [OK] {var} — {desc}")
            else:
                missing_required.append(f"  [MISSING] {var} — {desc}")

        for var, desc in optional.items():
            val = os.environ.get(var)
            if val:
                present.append(f"  [OK] {var} — {desc}")
            else:
                print(f"  [INFO] {var} not set — {desc}")

        # Platform connectivity checks
        brevo_key = os.environ.get("BREVO_API_KEY")
        if brevo_key:
            print()
            print("  Platform connectivity checks:")
            self._check_brevo(brevo_key)

        # Check persistence directory
        from sellbird.vikara.persistence import _vikara_data_dir
        data_dir = _vikara_data_dir()
        print(f"  [OK] Data directory: {data_dir}")

        # Check persisted state files
        import json
        for fname in ("vikara_products.json", "vikara_proposals.json",
                       "vikara_approvals.json", "vikara_email_drafts.json",
                       "vikara_competitor_reports.json", "vikara_competitors.json",
                       "vikara_seo_audits.json", "vikara_growth_events.json"):
            path = data_dir / fname
            if path.exists():
                try:
                    with open(path) as f:
                        content = json.load(f)
                    count = len(content) if isinstance(content, (dict, list)) else 1
                    print(f"  [OK] {fname} — {count} record(s)")
                except (json.JSONDecodeError, OSError) as e:
                    print(f"  [CORRUPT] {fname} — {e}")
            else:
                print(f"  [NEW] {fname} — not yet created")

        print()
        if missing_required:
            print("  MISSING REQUIRED ENV VARS (for platform connections):")
            for m in missing_required:
                print(f"    {m}")
            print()
            print("  Add these to .env or export them before connecting ad/email platforms.")
            print("  Core OS functions (proposals, reports, SEO audit) work without them.")
            return 1

        print("  All required environment variables are set.")
        print("  You can connect platform APIs for read-only data collection.")
        return 0

    def _check_brevo(self, api_key: str) -> None:
        """Test Brevo API connectivity and report actionable issues."""
        import httpx
        import asyncio

        async def _probe():
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Try contacts endpoint — most likely to surface IP whitelist issues
                try:
                    r = await client.get(
                        "https://api.brevo.com/v3/contacts?limit=1",
                        headers={"api-key": api_key, "Accept": "application/json"},
                    )
                    if r.status_code == 401:
                        body = r.json() if r.text else {}
                        msg = body.get("message", "")
                        if "unrecognised IP" in msg:
                            import re
                            ips = re.findall(r"\d+\.\d+\.\d+\.\d+", msg)
                            ip = ips[0] if ips else "unknown"
                            print(
                                f"    [BLOCKED] Brevo — IP {ip} not whitelisted. "
                                f"Add it in Brevo dashboard → Settings → API keys → IPs."
                            )
                        else:
                            print(f"    [BLOCKED] Brevo — invalid API key (401).")
                    elif r.status_code == 200:
                        print("    [OK] Brevo — contacts endpoint reachable.")
                    elif r.status_code == 403:
                        print(
                            "    [LIMITED] Brevo — key valid but lacks contacts permission. "
                            "Edit key scopes in Brevo dashboard."
                        )
                    else:
                        print(f"    [UNKNOWN] Brevo — HTTP {r.status_code}: {r.text[:80]}")
                except Exception as e:
                    print(f"    [ERROR] Brevo — connection failed: {e}")

                # Try emailCampaigns to check campaign permission
                try:
                    r = await client.get(
                        "https://api.brevo.com/v3/emailCampaigns?limit=1",
                        headers={"api-key": api_key, "Accept": "application/json"},
                    )
                    if r.status_code == 200:
                        print("    [OK] Brevo — emailCampaigns endpoint reachable.")
                    elif r.status_code == 403:
                        print(
                            "    [LIMITED] Brevo — key lacks campaigns.email permission. "
                            "Edit key scopes in Brevo dashboard."
                        )
                    elif r.status_code == 401:
                        print("    [BLOCKED] Brevo — invalid API key (401 on campaigns).")
                    else:
                        print(
                            f"    [UNKNOWN] Brevo — campaigns HTTP {r.status_code}: {r.text[:80]}"
                        )
                except Exception as e:
                    print(f"    [ERROR] Brevo — campaigns check failed: {e}")

        asyncio.run(_probe())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vikara", description="Vikara Marketing OS — AI Marketing Director"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("overview", help="Portfolio-wide marketing overview")
    sub.add_parser("products", help="List registered products")

    p_reg = sub.add_parser("register-product", help="Register a new product")
    p_reg.add_argument("--id", required=True)
    p_reg.add_argument("--name", required=True)
    p_reg.add_argument("--description", required=True)
    p_reg.add_argument("--website", default=None)
    p_reg.add_argument("--goal", default=None)
    p_reg.add_argument("--audience", default=None)
    p_reg.add_argument("--reply-to", default=None)

    p_prop = sub.add_parser("propose", help="Propose a marketing action")
    p_prop.add_argument("--product", required=True)
    p_prop.add_argument(
        "--department", required=True,
        choices=["ads", "email", "seo", "competitors", "growth"],
    )

    p_props = sub.add_parser("proposals", help="List proposals")
    p_props.add_argument("--status", choices=[s.value for s in ProposalStatus])

    p_app = sub.add_parser("approve", help="Approve a proposal")
    p_app.add_argument("id", help="Proposal ID")

    p_rej = sub.add_parser("reject", help="Reject a proposal")
    p_rej.add_argument("id", help="Proposal ID")
    p_rej.add_argument("--reason", default="")

    p_rep = sub.add_parser("report", help="Generate a report")
    p_rep.add_argument("type", choices=["daily", "weekly", "monthly"])
    p_rep.add_argument("--product", default=None)

    p_seo = sub.add_parser("seo", help="SEO audit")
    p_seo.add_argument("product", help="Product ID")
    p_seo.add_argument("--max-pages", type=int, default=50, help="Max pages to crawl (default: 50)")

    p_seo_report = sub.add_parser("seo-report", help="Full structured SEO audit report (marketingskills format)")
    p_seo_report.add_argument("product", help="Product ID")
    p_seo_report.add_argument("--max-pages", type=int, default=50, help="Max pages to crawl (default: 50)")

    p_payback = sub.add_parser("payback", help="Payback period / LTV:CAC analysis")
    p_payback.add_argument("product", help="Product ID")
    p_payback.add_argument("--ltv", default=None, help="Lifetime value (e.g. $500)")
    p_payback.add_argument("--cac", default=None, help="Customer acquisition cost (e.g. $50)")
    p_payback.add_argument("--gross-margin", type=float, default=None, help="Gross margin as decimal (e.g. 0.8)")
    p_payback.add_argument("--monthly-revenue", type=float, default=None, help="Monthly revenue")
    p_payback.add_argument("--monthly-spend", type=float, default=None, help="Monthly ad spend")

    p_meta = sub.add_parser("meta-decision", help="Meta Ads kill/graduate/scale decision")
    p_meta.add_argument("campaign_id", help="Campaign ID")
    p_meta.add_argument("--tcpl", type=float, default=None, help="Target cost per lead/purchase")
    p_meta.add_argument("--current-cpa", type=float, default=None, help="Current CPA")
    p_meta.add_argument("--ad-count", type=int, default=0, help="Current ad count")
    p_meta.add_argument("--fatigue", default="low", choices=["low", "medium", "high"], help="Creative fatigue level")

    p_gs = sub.add_parser("google-search", help="Google Search Ads recommendations")
    p_gs.add_argument("product", help="Product ID")

    p_budget = sub.add_parser("budget", help="Budget allocation plan")
    p_budget.add_argument("total", type=float, help="Total monthly budget")
    p_budget.add_argument("--phase", default="testing", choices=["testing", "scaling"], help="Budget phase")

    sub.add_parser("alerts", help="Pending approvals and proposals")

    p_cc = sub.add_parser("config-check", help="Validate environment and configuration")
    p_cc.add_argument("--fix", action="store_true", help="Show how to fix missing vars")

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    app = VikaraApp()

    # Handle proposals with --status (second parser entry overrides first)
    if args.command == "proposals" and hasattr(args, "status") and args.status:
        return app.cmd_proposals(args)

    cmd_map = {
        "overview": app.cmd_overview,
        "products": app.cmd_products,
        "register-product": app.cmd_register_product,
        "propose": app.cmd_propose,
        "proposals": app.cmd_proposals,
        "approve": app.cmd_approve,
        "reject": app.cmd_reject,
        "report": app.cmd_report,
        "ads": app.cmd_ads,
        "email": app.cmd_email,
        "seo": app.cmd_seo,
        "seo-report": app.cmd_seo_report,
        "payback": app.cmd_payback,
        "meta-decision": app.cmd_meta_decision,
        "google-search": app.cmd_google_search,
        "budget": app.cmd_budget,
        "competitors": app.cmd_competitors,
        "growth": app.cmd_growth,
        "alerts": app.cmd_alerts,
        "config-check": app.cmd_config_check,
    }
    return cmd_map[args.command](args)


if __name__ == "__main__":
    import sys
    sys.exit(main())
