"""Vikara Marketing OS — Marketing Director.

Hermes Agent as the Marketing Director: intelligence and decision-making
layer. It researches, plans, proposes, analyses, and reports — but never
executes consequential actions without explicit approval.

Departments:
- Paid ads (research, propose, monitor, optimise — launch requires approval)
- Permission email (draft, segment, schedule — send requires approval)
- Cold outreach (Sellbird engine — send requires approval)
- SEO (research, audit, recommend)
- Competitor intel (research, monitor, report)
- Growth analytics (events, CAC, LTV, churn)
- Reporting (daily, weekly, monthly)

All proposals carry: product_id, action, payload, rationale, evidence,
estimated impact, and required approval. Status flows:
Proposed -> Approved -> Executing -> Completed / Failed / Rejected.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sellbird.vikara.persistence import read_json, write_json


class ProposalStatus(str, Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class Department(str, Enum):
    PAID_ADS = "paid_ads"
    EMAIL = "email"
    COLD_OUTREACH = "cold_outreach"
    SEO = "seo"
    COMPETITOR_INTEL = "competitor_intel"
    GROWTH_ANALYTICS = "growth_analytics"
    REPORTING = "reporting"


@dataclass
class Proposal:
    """A marketing action proposed by the Marketing Director.

    An approval must be tied to the exact action and payload. If the
    payload changes materially after approval, re-approval is required.
    """

    id: str
    department: Department
    product_id: str
    action: str                      # e.g. "launch_google_ads_campaign"
    payload: dict                    # exact payload to execute
    rationale: str                   # why this action, evidence
    estimated_impact: str            # expected business outcome
    cost_estimate: Optional[str] = None
    time_to_results: Optional[str] = None
    confidence: str = "medium"       # low / medium / high
    risk: str = "low"                # low / medium / high
    dependencies: list[str] = field(default_factory=list)
    status: ProposalStatus = ProposalStatus.PROPOSED
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    approved_at: Optional[str] = None
    executed_at: Optional[str] = None
    completed_at: Optional[str] = None
    rejection_reason: Optional[str] = None
    execution_result: Optional[dict] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["department"] = self.department.value
        d["status"] = self.status.value
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Proposal":
        d = dict(d)
        d["department"] = Department(d["department"])
        d["status"] = ProposalStatus(d["status"])
        return cls(**d)


class MarketingDirector:
    """Core intelligence layer. Proposes actions; never executes without
    explicit approval.

    Methods return Proposal objects (or lists thereof). Execution is
    handled by the caller (you, directly in the platform) or by Sellbird
    for cold outreach.
    """

    def __init__(self, product_registry, state_manager=None):
        self.registry = product_registry
        self._state = state_manager
        self._proposals: dict[str, Proposal] = {}
        self._counter = 0
        self._load()

    # ------------------------------------------------------------------ #
    # Proposal lifecycle
    # ------------------------------------------------------------------ #
    def _next_id(self) -> str:
        self._counter += 1
        return f"vikara-{self._counter:06d}"

    def propose(self, proposal: Proposal) -> Proposal:
        """Register a new proposal. Status is always PROPOSED initially."""
        proposal.status = ProposalStatus.PROPOSED
        proposal.created_at = datetime.now(timezone.utc).isoformat()
        self._proposals[proposal.id] = proposal
        self._persist()
        return proposal

    def get_proposal(self, proposal_id: str) -> Optional[Proposal]:
        return self._proposals.get(proposal_id)

    def list_proposals(
        self, status: Optional[ProposalStatus] = None,
        product_id: Optional[str] = None,
    ) -> list[Proposal]:
        results = list(self._proposals.values())
        if status is not None:
            results = [p for p in results if p.status == status]
        if product_id is not None:
            results = [p for p in results if p.product_id == product_id]
        return sorted(results, key=lambda p: p.created_at, reverse=True)

    def approve(self, proposal_id: str) -> Proposal:
        """Mark a proposal as approved. Execution is separate."""
        p = self._proposals.get(proposal_id)
        if not p:
            raise KeyError(f"Proposal {proposal_id} not found")
        if p.status != ProposalStatus.PROPOSED:
            raise ValueError(f"Proposal {proposal_id} is {p.status}, not proposed")
        p.status = ProposalStatus.APPROVED
        p.approved_at = datetime.now(timezone.utc).isoformat()
        self._persist()
        return p

    def reject(self, proposal_id: str, reason: str = "") -> Proposal:
        p = self._proposals.get(proposal_id)
        if not p:
            raise KeyError(f"Proposal {proposal_id} not found")
        p.status = ProposalStatus.REJECTED
        p.rejection_reason = reason
        self._persist()
        return p

    def mark_executing(self, proposal_id: str) -> Proposal:
        p = self._proposals.get(proposal_id)
        if not p:
            raise KeyError(f"Proposal {proposal_id} not found")
        p.status = ProposalStatus.EXECUTING
        p.executed_at = datetime.now(timezone.utc).isoformat()
        self._persist()
        return p

    def mark_completed(self, proposal_id: str, result: Optional[dict] = None) -> Proposal:
        p = self._proposals.get(proposal_id)
        if not p:
            raise KeyError(f"Proposal {proposal_id} not found")
        p.status = ProposalStatus.COMPLETED
        p.completed_at = datetime.now(timezone.utc).isoformat()
        if result:
            p.execution_result = result
        self._persist()
        return p

    def mark_failed(self, proposal_id: str, error: str) -> Proposal:
        p = self._proposals.get(proposal_id)
        if not p:
            raise KeyError(f"Proposal {proposal_id} not found")
        p.status = ProposalStatus.FAILED
        p.execution_result = {"error": error}
        self._persist()
        return p

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _persist(self) -> None:
        write_json(
            "vikara_proposals",
            {pid: p.to_dict() for pid, p in self._proposals.items()},
        )

    def _load(self) -> None:
        data = read_json("vikara_proposals")
        if data:
            self._proposals = {
                pid: Proposal.from_dict(d) for pid, d in data.items()
            }
            self._counter = max(self._counter, len(self._proposals))

    # ------------------------------------------------------------------ #
    # Department: strategic recommendations
    # ------------------------------------------------------------------ #
    def portfolio_overview(self) -> dict:
        """Central portfolio-wide marketing overview."""
        products = self.registry.list()
        proposals = self.list_proposals()
        pending = [p for p in proposals if p.status == ProposalStatus.PROPOSED]
        return {
            "products": [p.name for p in products],
            "total_products": len(products),
            "pending_proposals": len(pending),
            "pending_by_department": {
                d.value: len([p for p in pending if p.department == d])
                for d in Department
            },
            "recommendation": self._top_recommendation(products, pending),
        }

    def _top_recommendation(
        self, products: list, pending: list[Proposal]
    ) -> str:
        if not products:
            return "No products registered yet."
        if pending:
            return (
                f"{len(pending)} proposal(s) awaiting approval. "
                f"Review and approve the highest-impact one first."
            )
        return (
            f"All proposals for {len(products)} product(s) are resolved. "
            "Use 'research' or 'analyse' to find new opportunities."
        )

    # ------------------------------------------------------------------ #
    # Paid ads proposals (Section 4 of spec)
    # ------------------------------------------------------------------ #
    def propose_paid_ads_research(self, product_id: str, platforms: list[str]) -> Proposal:
        """Research advertising opportunities for a product."""
        p = self.registry.get(product_id)
        if not p:
            raise ValueError(f"Unknown product: {product_id}")
        payload = {
            "product_id": product_id,
            "product_name": p.name,
            "platforms": platforms,
            "research_type": "advertising_opportunities",
            "target_audience": p.target_audience,
            "conversion_goal": p.conversion_goal,
        }
        return self.propose(Proposal(
            id=self._next_id(),
            department=Department.PAID_ADS,
            product_id=product_id,
            action="research_advertising_opportunities",
            payload=payload,
            rationale=(
                f"Identify where {p.name}'s target audience "
                f"({p.target_audience}) is most reachable via paid ads."
            ),
            estimated_impact="Prioritise the highest-intent platform first.",
            confidence="medium",
        ))

    def propose_paid_ads_campaign(
        self, product_id: str, platform: str, budget_daily: str,
        objective: str, audience: str,
    ) -> Proposal:
        """Propose a paid advertising campaign. Launch requires approval."""
        p = self.registry.get(product_id)
        payload = {
            "product_id": product_id,
            "product_name": p.name,
            "platform": platform,
            "budget_daily": budget_daily,
            "objective": objective,
            "audience": audience,
            "landing_page": p.website,
            "tracking_parameters": {"utm_source": platform, "utm_medium": "cpc", "utm_campaign": product_id},
        }
        return self.propose(Proposal(
            id=self._next_id(),
            department=Department.PAID_ADS,
            product_id=product_id,
            action="launch_paid_ads_campaign",
            payload=payload,
            rationale=(
                f"Launch {platform} campaign for {p.name} targeting "
                f"{audience} with objective {objective}."
            ),
            estimated_impact=f"Drive {objective} for {p.name}.",
            cost_estimate=budget_daily,
            confidence="medium",
            risk="medium",
        ))

    # ------------------------------------------------------------------ #
    # Email proposals (Section 7 of spec - permission-based)
    # ------------------------------------------------------------------ #
    def propose_email_campaign(
        self, product_id: str, campaign_type: str, segment: str,
        subject_line: str, body_draft: str,
    ) -> Proposal:
        """Propose a permission-based email campaign. Sending requires approval."""
        p = self.registry.get(product_id)
        payload = {
            "product_id": product_id,
            "product_name": p.name,
            "campaign_type": campaign_type,
            "segment": segment,
            "reply_to": p.reply_to_email,
            "subject_line": subject_line,
            "body_draft": body_draft,
            "provider": "brevo",
        }
        return self.propose(Proposal(
            id=self._next_id(),
            department=Department.EMAIL,
            product_id=product_id,
            action="send_email_campaign",
            payload=payload,
            rationale=(
                f"Send {campaign_type} email to {segment} segment for {p.name}."
            ),
            estimated_impact=f"Engage {segment} subscribers for {p.name}.",
            confidence="medium",
        ))

    # ------------------------------------------------------------------ #
    # SEO proposals (Section 10 of spec)
    # ------------------------------------------------------------------ #
    def propose_seo_opportunities(self, product_id: str) -> Proposal:
        """Research SEO opportunities for a product."""
        p = self.registry.get(product_id)
        payload = {
            "product_id": product_id,
            "product_name": p.name,
            "website": p.website,
            "research_type": "seo_opportunities",
        }
        return self.propose(Proposal(
            id=self._next_id(),
            department=Department.SEO,
            product_id=product_id,
            action="research_seo_opportunities",
            payload=payload,
            rationale=(
                f"Find keyword and content opportunities for {p.name}."
            ),
            estimated_impact="Improve organic visibility and conversions.",
            confidence="medium",
        ))

    # ------------------------------------------------------------------ #
    # Competitor intel (Section 9 of spec)
    # ------------------------------------------------------------------ #
    def propose_competitor_research(self, product_id: str, competitors: list[str]) -> Proposal:
        """Research competitors for a product."""
        p = self.registry.get(product_id)
        payload = {
            "product_id": product_id,
            "product_name": p.name,
            "competitors": competitors,
            "research_type": "competitor_intelligence",
        }
        return self.propose(Proposal(
            id=self._next_id(),
            department=Department.COMPETITOR_INTEL,
            product_id=product_id,
            action="research_competitors",
            payload=payload,
            rationale=(
                f"Analyse competitor positioning for {p.name}."
            ),
            estimated_impact="Identify differentiation opportunities.",
            confidence="medium",
        ))

    # ------------------------------------------------------------------ #
    # Growth analytics (Section 12-13 of spec)
    # ------------------------------------------------------------------ #
    def propose_growth_analysis(self, product_id: str) -> Proposal:
        """Analyse product growth events and acquisition efficiency."""
        p = self.registry.get(product_id)
        payload = {
            "product_id": product_id,
            "product_name": p.name,
            "analysis_type": "growth_and_acquisition",
            "metrics": ["cac", "ltv", "roas", "trial_to_paid", "churn"],
        }
        return self.propose(Proposal(
            id=self._next_id(),
            department=Department.GROWTH_ANALYTICS,
            product_id=product_id,
            action="analyse_growth_metrics",
            payload=payload,
            rationale=(
                f"Calculate CAC, LTV, ROAS and trial-to-paid for {p.name}."
            ),
            estimated_impact="Identify most efficient acquisition channel.",
            confidence="medium",
        ))
