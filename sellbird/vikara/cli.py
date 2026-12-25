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
import sys
from typing import Optional

from sellbird.vikara.product_registry import ProductRegistry, Product
from sellbird.vikara.marketing_director import (
    MarketingDirector, Department, ProposalStatus,
)
from sellbird.vikara.paid_ads import PaidAdsPlanner
from sellbird.vikara.brevo_email import BrevoEmailPlanner
from sellbird.vikara.seo_intel import SEOIntel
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

    sub.add_parser("alerts", help="Pending approvals and proposals")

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
        "competitors": app.cmd_competitors,
        "growth": app.cmd_growth,
        "alerts": app.cmd_alerts,
    }
    return cmd_map[args.command](args)


if __name__ == "__main__":
    import sys
    sys.exit(main())
