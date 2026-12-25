"""Vikara Marketing OS — Paid Advertising.

Researches, plans, and proposes paid advertising campaigns across
Google Ads, Meta Ads (Facebook/Instagram), and TikTok Ads.

Frameworks adapted from coreyhaines31/marketingskills (ads skill):
- Payback period / LTV:CAC analysis
- Meta decision system (TCPL-anchored kill/graduate/scale)
- Google Search playbook (intent ladder, match types, negatives, PMax)
- Budget allocation rules (70/30 testing, 20% scaling increments)
- Platform selection guide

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


@dataclass
class PaybackAnalysis:
    """Payback period analysis from marketingskills payback-period reference."""

    product_id: str
    product_name: str
    ltv: Optional[str]
    cac: Optional[str]
    ltv_cac_ratio: Optional[str]
    gross_margin_payback_months: Optional[str]
    cohort_recovery_target: str = "3-12 months"
    note: str = (
        "LTV:CAC is useful but has 4 flaws (see marketingskills "
        "references/payback-period.md). Gross-margin payback is preferred."
    )


@dataclass
class MetaDecision:
    """Meta Ads kill/graduate/scale decision from marketingskills meta-decision-system."""

    campaign_id: str
    tcpl: Optional[float]        # Target Cost Per Lead / Purchase
    current_cpa: Optional[float]
    action: str                  # kill / graduate / scale / hold
    reason: str
    fatigue_band: Optional[str]  # low / medium / high
    ad_count_ceiling: int


@dataclass
class GoogleSearchRecommendation:
    """Google Search Ads recommendations from marketingskills google-search-playbook."""

    intent_ladder: list[str]     # branded, category, competitor, problem-aware
    match_type_gates: dict       # match_type -> when to use
    negative_keywords: list[str]
    pmax_guardrails: list[str]
    structure: str


class PaidAdsPlanner:
    """Prepares paid advertising proposals. Never launches or changes
    live campaigns without approval."""

    SUPPORTED_PLATFORMS = ("google_ads", "meta_ads", "tiktok_ads")

    PLATFORM_GUIDE = {
        "google_ads": {
            "best_for": "High-intent search traffic",
            "use_when": "People actively search for your solution",
            "audience_knowledge_ratio": "40% creative / 60% targeting",
        },
        "meta_ads": {
            "best_for": "Demand generation, visual products",
            "use_when": "Creating demand, strong creative assets",
            "audience_knowledge_ratio": "80%+ creative / 20% targeting",
        },
        "tiktok_ads": {
            "best_for": "Younger demographics, viral creative",
            "use_when": "Audience skews 18-34, video capacity",
            "audience_knowledge_ratio": "70% creative / 30% targeting",
        },
    }

    def __init__(self):
        self.accounts: dict[str, AdAccount] = {}

    def register_account(self, platform: str, account_id: Optional[str] = None) -> AdAccount:
        if platform not in self.SUPPORTED_PLATFORMS:
            raise ValueError(f"Unsupported platform: {platform}")
        acct = AdAccount(platform=platform, account_id=account_id)
        self.accounts[platform] = acct
        return acct

    # ------------------------------------------------------------------ #
    # Platform recommendation (enhanced with marketingskills guide)
    # ------------------------------------------------------------------ #
    def recommend_platform(
        self, product_name: str, target_audience: str, conversion_goal: str,
    ) -> dict:
        """Recommend which platform(s) to advertise on based on product
        characteristics. Returns reasoning, not a decision."""
        reasoning = []
        if conversion_goal in ("signup", "trial", "demo"):
            reasoning.append(
                "Google Search Ads: high-intent users actively searching "
                "for a solution. (40% creative / 60% targeting)"
            )
        if conversion_goal in ("signup", "trial"):
            reasoning.append(
                "Meta Ads: strong for visual products and interest-based "
                "targeting. (80%+ creative / 20% targeting)"
            )
        if target_audience.lower() in ("gen z", "young adults", "consumers"):
            reasoning.append(
                "TikTok Ads: effective for reaching younger audiences with "
                "short-form video. (70% creative / 30% targeting)"
            )
        if not reasoning:
            reasoning.append(
                "Start with Google Search Ads for direct-response goals; "
                "add Meta for awareness."
            )
        return {
            "product": product_name,
            "platform_guide": self.PLATFORM_GUIDE,
            "recommendation": reasoning,
            "note": (
                "Platform selection requires budget and audience validation. "
                "Audience knowledge should feed creative first, targeting filters second."
            ),
        }

    # ------------------------------------------------------------------ #
    # Campaign proposal
    # ------------------------------------------------------------------ #
    def build_campaign_proposal(
        self, product_id: str, product_name: str, platform: str,
        budget_daily: str, objective: str, audience: str,
        website: Optional[str] = None,
    ) -> CampaignProposal:
        """Build a campaign proposal. Does not launch anything."""
        if platform not in self.SUPPORTED_PLATFORMS:
            raise ValueError(f"Unsupported platform: {platform}")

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

    # ------------------------------------------------------------------ #
    # Payback period analysis (marketingskills payback-period reference)
    # ------------------------------------------------------------------ #
    def calculate_payback(
        self, product_id: str, product_name: str,
        ltv: Optional[str] = None, cac: Optional[str] = None,
        gross_margin: Optional[float] = None,
        monthly_revenue: Optional[float] = None,
        monthly_spend: Optional[float] = None,
    ) -> PaybackAnalysis:
        """Calculate payback period and LTV:CAC.

        Labels LTV:CAC limitations (4 flaws per marketingskills).
        Prefers gross-margin payback over LTV:CAC.
        """
        ltv_cac_ratio = None
        payback_months = None

        if ltv and cac:
            try:
                ltv_val = float(ltv.replace("$", "").replace(",", ""))
                cac_val = float(cac.replace("$", "").replace(",", ""))
                if cac_val > 0:
                    ltv_cac_ratio = f"{ltv_val / cac_val:.2f}x"
            except ValueError:
                pass

        if gross_margin and monthly_revenue and monthly_spend and monthly_spend > 0:
            monthly_gross_profit = monthly_revenue * gross_margin
            if monthly_gross_profit > 0:
                payback_months = f"{monthly_spend / monthly_gross_profit:.1f}"

        return PaybackAnalysis(
            product_id=product_id,
            product_name=product_name,
            ltv=ltv,
            cac=cac,
            ltv_cac_ratio=ltv_cac_ratio,
            gross_margin_payback_months=payback_months,
        )

    # ------------------------------------------------------------------ #
    # Meta Ads decision system (TCPL-anchored kill/graduate/scale)
    # ------------------------------------------------------------------ #
    def meta_decision(
        self, campaign_id: str, tcpl: Optional[float],
        current_cpa: Optional[float], ad_count: int,
        fatigue_level: str = "low",
    ) -> MetaDecision:
        """Meta Ads kill/graduate/scale decision.

        Based on marketingskills meta-decision-system.md:
        - TCPL-anchored decision tree
        - Ad-count ceiling (never 30%+ budget increase in one move)
        - Fatigue bands
        - 3-5 days between budget increases for algorithm learning
        """
        action = "hold"
        reason = "Insufficient data to decide"

        if tcpl is None or current_cpa is None:
            action = "hold"
            reason = "TCPL or current CPA not set — wait for data"
        elif current_cpa > tcpl * 1.25:
            action = "kill"
            reason = f"CPA (${current_cpa:.2f}) exceeds TCPL (${tcpl:.2f}) by >25%"
        elif current_cpa < tcpl * 0.85:
            action = "scale"
            reason = f"CPA (${current_cpa:.2f}) is 15%+ below TCPL (${tcpl:.2f})"
        else:
            action = "graduate"
            reason = f"CPA (${current_cpa:.2f}) within 15% of TCPL (${tcpl:.2f})"

        # Ad-count ceiling: never increase budget >20% at a time
        max_ad_count = max(3, min(10, ad_count + 2))

        return MetaDecision(
            campaign_id=campaign_id,
            tcpl=tcpl,
            current_cpa=current_cpa,
            action=action,
            reason=reason,
            fatigue_band=fatigue_level,
            ad_count_ceiling=max_ad_count,
        )

    # ------------------------------------------------------------------ #
    # Google Search Ads recommendations (marketingskills google-search-playbook)
    # ------------------------------------------------------------------ #
    def google_search_recommendations(
        self, product_name: str, audience: str,
    ) -> GoogleSearchRecommendation:
        """Google Search Ads structure and targeting recommendations.

        Based on marketingskills google-search-playbook.md:
        - Intent ladder: branded, category, competitor, problem-aware
        - Match-type gates
        - Negative keywords
        - PMax guardrails
        """
        return GoogleSearchRecommendation(
            intent_ladder=[
                "Branded: [product_name] / [product_name] alternative",
                "Category: [core keyword] software / tool / platform",
                "Competitor: [competitor] alternative / vs [competitor]",
                "Problem-aware: how to [solve problem] / best [category]",
            ],
            match_type_gates={
                "exact": "High-intent, high-volume terms — bid aggressively",
                "phrase": "Medium-intent variations — bid moderately",
                "broad": "Discovery only — pair with smart bidding, monitor closely",
            },
            negative_keywords=[
                "free", "cheap", "cracked", "torrent", "open source alternative",
                "jobs", "career", "salary", "login", "support",
            ],
            pmax_guardrails=[
                "Never run PMax without conversion tracking",
                "Set max CPC caps to prevent auction inflation",
                "Exclude branded searches from PMax if running Search campaigns",
                "Review placement reports weekly",
            ],
            structure=(
                "Account -> Campaign [Objective]-[Audience] -> "
                "Ad Group [Match Type] -> Ad [Variation]"
            ),
        )

    # ------------------------------------------------------------------ #
    # Budget allocation rules (marketingskills ads skill)
    # ------------------------------------------------------------------ #
    def budget_allocation_plan(
        self, total_monthly_budget: float, phase: str = "testing",
    ) -> dict:
        """Budget allocation plan.

        Testing phase (first 2-4 weeks):
        - 70% to proven/safe campaigns
        - 30% to testing new audiences/creative

        Scaling phase:
        - Consolidate into winning combinations
        - Increase budgets ~20% at a time — never 30%+ in one move
        - Wait 3-5 days between increases
        """
        if phase == "testing":
            safe = total_monthly_budget * 0.70
            testing = total_monthly_budget * 0.30
            return {
                "phase": "testing",
                "safe_campaigns": round(safe, 2),
                "testing_campaigns": round(testing, 2),
                "rule": "70% proven / 30% testing",
            }
        elif phase == "scaling":
            return {
                "phase": "scaling",
                "total_budget": round(total_monthly_budget, 2),
                "rule": (
                    "Consolidate into winning combinations. Increase "
                    "~20% at a time, never 30%+ in one move. Wait 3-5 "
                    "days between increases for algorithm learning."
                ),
                "max_single_increase_pct": 20,
                "min_days_between_increases": 3,
            }
        else:
            return {
                "phase": phase,
                "total_budget": round(total_monthly_budget, 2),
                "rule": "Validate phase before allocating.",
            }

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
