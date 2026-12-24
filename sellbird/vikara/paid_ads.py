"""Vikara Marketing OS — Paid Advertising.

Researches, plans, and proposes paid advertising campaigns across
Google Ads, Meta Ads (Facebook/Instagram), and TikTok Ads.

Launching, budget changes, targeting changes, and pausing live campaigns
require explicit approval. Hermes may only research, analyse, and prepare
proposals.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AdAccount:
    platform: str          # google_ads / meta_ads / tiktok_ads
    account_id: Optional[str]
    connected: bool = False
    authenticated_at: Optional[str] = None
    currency: Optional[str] = None
    time_zone: Optional[str] = None


@dataclass
class CampaignProposal:
    product_id: str
    product_name: str
    platform: str
    campaign_name: str
    objective: str           # awareness / traffic / leads / sales / app_promotion
    budget_daily: str
    audience: str
    geo_targeting: list[str]
    ad_groups: list[dict]    # name, keywords, match_types
    ad_copy: list[dict]      # headlines, descriptions, CTAs
    landing_page: str
    tracking_params: dict
    estimated_cpm: Optional[str] = None
    estimated_ctr: Optional[str] = None
    expected_outcome: Optional[str] = None
    requires_approval: bool = True


class PaidAdsPlanner:
    """Prepares paid advertising proposals. Never launches or changes
    live campaigns without approval."""

    SUPPORTED_PLATFORMS = ("google_ads", "meta_ads", "tiktok_ads")

    def __init__(self):
        self.accounts: dict[str, AdAccount] = {}

    def register_account(self, platform: str, account_id: Optional[str] = None) -> AdAccount:
        if platform not in self.SUPPORTED_PLATFORMS:
            raise ValueError(f"Unsupported platform: {platform}")
        acct = AdAccount(platform=platform, account_id=account_id)
        self.accounts[platform] = acct
        return acct

    def recommend_platform(
        self, product_name: str, target_audience: str, conversion_goal: str,
    ) -> dict:
        """Recommend which platform(s) to advertise on based on product
        characteristics. Returns reasoning, not a decision."""
        reasoning = []
        if conversion_goal in ("signup", "trial", "demo"):
            reasoning.append(
                "Google Search Ads: high-intent users actively searching "
                "for a solution."
            )
        if conversion_goal in ("signup", "trial"):
            reasoning.append(
                "Meta Ads: strong for visual products and interest-based "
                "targeting."
            )
        if target_audience.lower() in ("gen z", "young adults", "consumers"):
            reasoning.append(
                "TikTok Ads: effective for reaching younger audiences with "
                "short-form video."
            )
        if not reasoning:
            reasoning.append(
                "Start with Google Search Ads for direct-response goals; "
                "add Meta for awareness."
            )
        return {
            "product": product_name,
            "recommendation": reasoning,
            "note": "Platform selection requires budget and audience validation.",
        }

    def build_campaign_proposal(
        self, product_id: str, product_name: str, platform: str,
        budget_daily: str, objective: str, audience: str,
        website: Optional[str] = None,
    ) -> CampaignProposal:
        """Build a campaign proposal. Does not launch anything."""
        if platform not in self.SUPPORTED_PLATFORMS:
            raise ValueError(f"Unsupported platform: {platform}")

        # Generate ad group and copy recommendations
        ad_groups = self._recommend_ad_groups(platform, objective, audience)
        ad_copy = self._recommend_ad_copy(platform, product_name, objective)

        return CampaignProposal(
            product_id=product_id,
            product_name=product_name,
            platform=platform,
            campaign_name=f"{product_name} — {platform} — {objective}",
            objective=objective,
            budget_daily=budget_daily,
            audience=audience,
            geo_targeting=[],
            ad_groups=ad_groups,
            ad_copy=ad_copy,
            landing_page=website or "",
            tracking_params={
                "utm_source": platform,
                "utm_medium": "cpc",
                "utm_campaign": product_id.replace(" ", "_").lower(),
            },
            expected_outcome=(
                f"Drive {objective} for {product_name} via {platform}. "
                "Actual performance depends on auction competition and creative quality."
            ),
        )

    def _recommend_ad_groups(self, platform: str, objective: str, audience: str) -> list[dict]:
        groups = [
            {"name": "Core offering", "keywords": [], "match_types": ["exact", "phrase"]},
            {"name": "Competitor alternatives", "keywords": [], "match_types": ["phrase", "broad"]},
            {"name": "Problem-aware", "keywords": [], "match_types": ["broad"]},
        ]
        if platform == "tiktok_ads":
            groups = [
                {"name": "Interest-based", "audiences": [audience], "placements": ["for-you"]},
                {"name": "Lookalike", "audiences": [], "placements": ["for-you"]},
            ]
        return groups

    def _recommend_ad_copy(self, platform: str, product_name: str, objective: str) -> list[dict]:
        base = [
            {
                "headline": f"{product_name} for {objective}",
                "description": f"Solve {objective} with {product_name}.",
                "cta": "Learn more",
            },
            {
                "headline": f"Try {product_name} today",
                "description": f"Join teams using {product_name} for {objective}.",
                "cta": "Get started",
            },
        ]
        if platform == "tiktok_ads":
            base = [
                {
                    "headline": f"{product_name} in 60 seconds",
                    "description": f"See how {product_name} works.",
                    "cta": "Shop now",
                }
            ]
        return base

    def monitor_metrics(self) -> list[str]:
        """Return the metrics Hermes tracks for paid ads (read-only)."""
        return [
            "impressions", "reach", "clicks", "ctr", "cpc", "cpm",
            "conversions", "conversion_rate", "cpa", "spend", "roas",
            "attributed_revenue",
        ]

    def detect_anomalies(self, current: dict, baseline: dict) -> list[str]:
        """Flag abnormal performance changes vs baseline. Returns human-readable
        flags; never claims an ad is running unless the platform confirms it."""
        flags = []
        for metric in ("spend", "ctr", "cpc", "cpa", "roas"):
            cur = current.get(metric)
            base = baseline.get(metric)
            if cur is None or base is None or base == 0:
                continue
            change = (cur - base) / abs(base)
            if abs(change) > 0.25:
                direction = "increase" if change > 0 else "decrease"
                flags.append(
                    f"{metric} {direction}ed by {abs(change):.0%} vs baseline "
                    f"({base} -> {cur}). Investigate before changing budget."
                )
        return flags
