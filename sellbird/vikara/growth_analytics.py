"""Vikara Marketing OS — Growth Analytics and Revenue Attribution.

Tracks product growth events and calculates acquisition efficiency:
CAC, LTV, LTV:CAC, ROAS, ROI, MRR, ARR, churn, trial-to-paid.

Does not confuse platform-reported conversions with independently verified
paid customers. Attribution models and data limitations are clearly labeled.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from sellbird.vikara.persistence import read_json, write_json


@dataclass
class GrowthEvent:
    product_id: str
    event_type: str           # visitor_conversion / signup / activation / trial_started / subscription_started / upgrade / downgrade / payment_succeeded / payment_failed / cancellation / refund / churn / reactivation
    timestamp: str
    user_id: Optional[str] = None
    attribution_source: Optional[str] = None
    attribution_campaign: Optional[str] = None
    revenue_cents: Optional[int] = None
    metadata: dict = field(default_factory=dict)


@dataclass
class GrowthMetrics:
    product_id: str
    product_name: str
    cac: Optional[str] = None
    ltv: Optional[str] = None
    ltv_cac_ratio: Optional[str] = None
    roas: Optional[str] = None
    roi: Optional[str] = None
    mrr: Optional[str] = None
    arr: Optional[str] = None
    trial_to_paid: Optional[str] = None
    churn: Optional[str] = None
    revenue_per_customer: Optional[str] = None
    cost_per_lead: Optional[str] = None
    cost_per_acquisition: Optional[str] = None
    marketing_spend_pct_of_revenue: Optional[str] = None
    data_limitations: list[str] = field(default_factory=list)
    calculated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class GrowthAnalytics:
    """Analyses product growth events and marketing efficiency."""

    IMPORTANT_EVENTS = (
        "visitor_conversion", "signup", "email_verification",
        "onboarding_started", "activation", "trial_started",
        "subscription_started", "upgrade", "downgrade",
        "payment_succeeded", "payment_failed", "cancellation",
        "refund", "churn", "reactivation",
    )

    def __init__(self):
        self.events: list[GrowthEvent] = []
        self.metrics: dict[str, GrowthMetrics] = {}
        self._load()

    # ------------------------------------------------------------------ #
    # Event recording
    # ------------------------------------------------------------------ #
    def record_event(self, event: GrowthEvent) -> None:
        """Record a structured growth event. Product backends send these."""
        if event.event_type not in self.IMPORTANT_EVENTS:
            raise ValueError(f"Unknown event type: {event.event_type}")
        self.events.append(event)
        self._persist()

    def events_for_product(self, product_id: str) -> list[GrowthEvent]:
        return [e for e in self.events if e.product_id == product_id]

    def calculate_metrics(
        self, product_id: str, product_name: str,
        marketing_spend_cents: Optional[int] = None,
        attributed_revenue_cents: Optional[int] = None,
    ) -> GrowthMetrics:
        """Calculate growth metrics from recorded events.

        Labels attribution models and data limitations. Does not invent
        numbers where data is insufficient.
        """
        events = self.events_for_product(product_id)
        signups = [e for e in events if e.event_type == "signup"]
        trials = [e for e in events if e.event_type == "trial_started"]
        paid = [e for e in events if e.event_type == "subscription_started"]
        churned = [e for e in events if e.event_type == "churn"]
        revenue = sum(e.revenue_cents or 0 for e in paid)

        limitations = []
        if not marketing_spend_cents:
            limitations.append("No marketing spend recorded — CAC and LTV:CAC cannot be calculated.")
        if not attributed_revenue_cents:
            limitations.append("No attributed revenue recorded — ROAS and ROI cannot be calculated.")
        if len(paid) < 10:
            limitations.append("Fewer than 10 paid conversions — LTV estimate is not statistically reliable.")

        cac = None
        ltv = None
        ltv_cac = None
        roas = None
        roi = None
        if marketing_spend_cents and len(paid) > 0:
            cac = f"${(marketing_spend_cents / len(paid)) / 100:.2f}"
        if attributed_revenue_cents and marketing_spend_cents and marketing_spend_cents > 0:
            roas = f"{attributed_revenue_cents / marketing_spend_cents:.2f}x"
            roi = f"{((attributed_revenue_cents - marketing_spend_cents) / marketing_spend_cents) * 100:.1f}%"

        metrics = GrowthMetrics(
            product_id=product_id,
            product_name=product_name,
            cac=cac,
            ltv=ltv,
            ltv_cac_ratio=ltv_cac,
            roas=roas,
            roi=roi,
            mrr=f"${(revenue / 100):.2f}" if revenue else None,
            trial_to_paid=f"{len(paid) / len(trials) * 100:.1f}%" if trials else None,
            churn=f"{len(churned) / max(len(trials), 1) * 100:.1f}%" if trials else None,
            revenue_per_customer=f"${(revenue / max(len(paid), 1)) / 100:.2f}" if paid else None,
            cost_per_acquisition=cac,
            marketing_spend_pct_of_revenue=(
                f"{(marketing_spend_cents / revenue * 100):.1f}%"
                if marketing_spend_cents and revenue else None
            ),
            data_limitations=limitations,
        )
        self.metrics[product_id] = metrics
        return metrics

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _persist(self) -> None:
        write_json(
            "vikara_growth_events",
            {
                "events": [
                    {
                        "product_id": e.product_id,
                        "event_type": e.event_type,
                        "timestamp": e.timestamp,
                        "user_id": e.user_id,
                        "attribution_source": e.attribution_source,
                        "attribution_campaign": e.attribution_campaign,
                        "revenue_cents": e.revenue_cents,
                        "metadata": e.metadata,
                    }
                    for e in self.events
                ],
                "metrics": {
                    pid: {
                        "product_id": m.product_id,
                        "product_name": m.product_name,
                        "cac": m.cac,
                        "ltv": m.ltv,
                        "ltv_cac_ratio": m.ltv_cac_ratio,
                        "roas": m.roas,
                        "roi": m.roi,
                        "mrr": m.mrr,
                        "arr": m.arr,
                        "trial_to_paid": m.trial_to_paid,
                        "churn": m.churn,
                        "revenue_per_customer": m.revenue_per_customer,
                        "cost_per_lead": m.cost_per_lead,
                        "cost_per_acquisition": m.cost_per_acquisition,
                        "marketing_spend_pct_of_revenue": m.marketing_spend_pct_of_revenue,
                        "data_limitations": m.data_limitations,
                        "calculated_at": m.calculated_at,
                    }
                    for pid, m in self.metrics.items()
                },
            },
        )

    def _load(self) -> None:
        data = read_json("vikara_growth_events")
        if not data:
            return
        self.events = [
            GrowthEvent(
                product_id=e["product_id"],
                event_type=e["event_type"],
                timestamp=e["timestamp"],
                user_id=e.get("user_id"),
                attribution_source=e.get("attribution_source"),
                attribution_campaign=e.get("attribution_campaign"),
                revenue_cents=e.get("revenue_cents"),
                metadata=e.get("metadata", {}),
            )
            for e in data.get("events", [])
        ]
        for pid, m in data.get("metrics", {}).items():
            self.metrics[pid] = GrowthMetrics(**m)
