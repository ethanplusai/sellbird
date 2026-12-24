"""Vikara Marketing OS — Reporting and Business Intelligence.

Generates daily, weekly, and monthly reports on demand and on schedule.
Distinguishes actual measurements from estimates and projections.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Report:
    report_type: str   # daily / weekly / monthly
    product_id: Optional[str]
    generated_at: str
    sections: dict
    data_limits: list[str] = field(default_factory=list)


class Reporting:
    """Generates marketing reports. Hermes compiles data; you read it."""

    def __init__(self, product_registry, marketing_director, growth_analytics,
                 paid_ads_planner, email_planner, seo_intel, competitor_intel):
        self.registry = product_registry
        self.director = marketing_director
        self.growth = growth_analytics
        self.ads = paid_ads_planner
        self.email = email_planner
        self.seo = seo_intel
        self.competitor = competitor_intel

    def daily_report(self, product_id: Optional[str] = None) -> Report:
        """Yesterday's spend, campaign performance, leads, signups, trials,
        paid conversions, revenue events, anomalies, failed workflows,
        priority actions."""
        products = [self.registry.get(product_id)] if product_id else self.registry.active()
        sections = {
            "spend_yesterday": "Not available — no ad platform connected.",
            "campaign_performance": "Not available — no ad platform connected.",
            "leads_generated": "0",
            "new_subscribers": "0",
            "signups_and_trials": "0",
            "paid_conversions": "0",
            "revenue_events": "0",
            "important_anomalies": [],
            "failed_workflows": [],
            "priority_actions": ["Connect ad platforms and Brevo to enable data collection."],
        }
        return Report(
            report_type="daily",
            product_id=product_id,
            generated_at=datetime.now(timezone.utc).isoformat(),
            sections=sections,
            data_limits=["No external platforms connected — all figures are placeholders."],
        )

    def weekly_report(self, product_id: Optional[str] = None) -> Report:
        """Channel performance, product growth, lead pipeline, email
        performance, campaign performance, SEO progress, conversion funnel,
        revenue and acquisition costs, wins/losses/bottlenecks, next week's
        priorities."""
        overview = self.director.portfolio_overview()
        sections = {
            "channel_performance": "Not available — no platforms connected.",
            "product_growth": overview,
            "lead_pipeline": "Use Sellbird `sellbird status` for cold outreach pipeline.",
            "email_performance": "Not available — Brevo not connected.",
            "campaign_performance": "Not available — no ad platforms connected.",
            "seo_progress": "Run SEO research via `vikara seo <product>`.",
            "conversion_funnel": "Not available — no growth events recorded.",
            "revenue_and_acquisition": "Not available — no spend/revenue data.",
            "wins_losses_bottlenecks": [],
            "next_week_priorities": [
                "Review pending proposals in the approval queue.",
                "Connect data sources (ad platforms, Brevo, Search Console).",
            ],
        }
        return Report(
            report_type="weekly",
            product_id=product_id,
            generated_at=datetime.now(timezone.utc).isoformat(),
            sections=sections,
            data_limits=["No external platforms connected — all figures are placeholders."],
        )

    def monthly_report(self, product_id: Optional[str] = None) -> Report:
        """Portfolio performance, product-by-product growth, marketing
        expenditure, revenue attribution, CAC/ROAS, channel efficiency,
        retention/churn, experiment results, market changes, budget
        recommendations, strategic priorities."""
        sections = {
            "portfolio_performance": self.director.portfolio_overview(),
            "product_by_product_growth": "Not available — no growth events.",
            "marketing_expenditure": "Not available — no ad platform connected.",
            "revenue_attribution": "Not available — no revenue events.",
            "cac_roas": "Not available — no spend/conversion data.",
            "channel_efficiency": "Not available — no channel data.",
            "retention_churn": "Not available — no growth events.",
            "experiment_results": "No experiments running.",
            "market_changes": "Run competitor research via `vikara competitors <product>`.",
            "budget_recommendations": [],
            "strategic_priorities": [
                "Connect data sources.",
                "Validate product registry.",
                "Review and approve pending proposals.",
            ],
        }
        return Report(
            report_type="monthly",
            product_id=product_id,
            generated_at=datetime.now(timezone.utc).isoformat(),
            sections=sections,
            data_limits=["No external platforms connected — all figures are placeholders."],
        )
