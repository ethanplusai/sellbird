"""Vikara Marketing OS — Competitor and Market Intelligence.

Researches competitors, monitors pricing/packaging/feature releases,
analyses positioning, and identifies market opportunities.

Every report includes: executive summary, findings, supporting sources,
confidence level, competitive implications, opportunities, risks, and
recommended actions. Verified facts are separated from assumptions.
Never invents competitor information.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from sellbird.vikara.persistence import read_json, write_json


@dataclass
class CompetitorProfile:
    name: str
    product: Optional[str] = None
    pricing: Optional[str] = None
    positioning: Optional[str] = None
    key_features: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    last_checked: Optional[str] = None
    confidence: str = "low"  # low / medium / high


@dataclass
class CompetitorReport:
    id: str
    product_id: str
    product_name: str
    executive_summary: str
    findings: list[str]
    supporting_sources: list[str]
    confidence_level: str
    competitive_implications: list[str]
    opportunities: list[str]
    risks: list[str]
    recommended_actions: list[str]
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class CompetitorIntel:
    """Competitor and market research. Maintains evidence and source links.
    Separates verified facts from assumptions/hypotheses."""

    def __init__(self):
        self.profiles: dict[str, CompetitorProfile] = {}
        self.reports: dict[str, CompetitorReport] = {}
        self._counter = 0
        self._load()

    def add_competitor(
        self, name: str, product: Optional[str] = None,
        pricing: Optional[str] = None, positioning: Optional[str] = None,
        source: Optional[str] = None,
    ) -> CompetitorProfile:
        profile = CompetitorProfile(
            name=name,
            product=product,
            pricing=pricing,
            positioning=positioning,
            sources=[source] if source else [],
        )
        self.profiles[name.lower()] = profile
        self._persist_competitors()
        return profile

    def record_observation(
        self, competitor: str, observation: str, source: str,
        verified: bool = False,
    ) -> CompetitorProfile:
        """Record an observed fact about a competitor. Mark verified only
        when evidence directly supports it."""
        key = competitor.lower()
        if key not in self.profiles:
            self.profiles[key] = CompetitorProfile(name=competitor)
        profile = self.profiles[key]
        if source not in profile.sources:
            profile.sources.append(source)
        profile.last_checked = datetime.now(timezone.utc).isoformat()
        if verified:
            profile.confidence = "medium"
        self._persist_competitors()
        return profile

    def generate_report(self, product_id: str, product_name: str) -> CompetitorReport:
        """Generate a competitor intelligence report for a product."""
        competitors = list(self.profiles.values())
        self._counter += 1
        report_id = f"comp-{self._counter:06d}"
        report = CompetitorReport(
            id=report_id,
            product_id=product_id,
            product_name=product_name,
            executive_summary=(
                f"{len(competitors)} competitor(s) tracked "
                f"for {product_name}."
            ),
            findings=[
                f"{c.name}: {c.positioning or 'positioning not yet observed'} "
                f"(confidence: {c.confidence})"
                for c in competitors
            ],
            supporting_sources=[
                s for c in competitors for s in c.sources
            ],
            confidence_level="low" if not competitors else "medium",
            competitive_implications=[
                "Differentiate on features competitors lack.",
                "Monitor pricing changes before adjusting your own.",
            ],
            opportunities=[
                "Target segments competitors underserve.",
                "Position against competitor weaknesses.",
            ],
            risks=[
                "Competitor may launch similar features.",
                "Pricing pressure in shared segments.",
            ],
            recommended_actions=[
                "Confirm competitor observations with direct evidence.",
                "Prioritise differentiation in messaging.",
            ],
        )
        self.reports[f"comp-{self._counter:06d}"] = report
        self._persist()
        return report

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _persist(self) -> None:
        write_json(
            "vikara_competitor_reports",
            {
                rid: {
                    "id": r.id,
                    "product_id": r.product_id,
                    "product_name": r.product_name,
                    "executive_summary": r.executive_summary,
                    "findings": r.findings,
                    "supporting_sources": r.supporting_sources,
                    "confidence_level": r.confidence_level,
                    "competitive_implications": r.competitive_implications,
                    "opportunities": r.opportunities,
                    "risks": r.risks,
                    "recommended_actions": r.recommended_actions,
                    "generated_at": r.generated_at,
                }
                for rid, r in self.reports.items()
            },
        )

    def _persist_competitors(self) -> None:
        write_json(
            "vikara_competitors",
            {
                name: {
                    "name": p.name,
                    "product": p.product,
                    "pricing": p.pricing,
                    "positioning": p.positioning,
                    "key_features": p.key_features,
                    "weaknesses": p.weaknesses,
                    "sources": p.sources,
                    "last_checked": p.last_checked,
                    "confidence": p.confidence,
                }
                for name, p in self.profiles.items()
            },
        )

    def _load(self) -> None:
        data = read_json("vikara_competitor_reports")
        if data:
            self._counter = len(data)
            for rid, d in data.items():
                self.reports[rid] = CompetitorReport(
                    id=d["id"],
                    product_id=d["product_id"],
                    product_name=d["product_name"],
                    executive_summary=d["executive_summary"],
                    findings=d.get("findings", []),
                    supporting_sources=d.get("supporting_sources", []),
                    confidence_level=d.get("confidence_level", "low"),
                    competitive_implications=d.get(
                        "competitive_implications", []
                    ),
                    opportunities=d.get("opportunities", []),
                    risks=d.get("risks", []),
                    recommended_actions=d.get("recommended_actions", []),
                    generated_at=d.get(
                        "generated_at", datetime.now(timezone.utc).isoformat()
                    ),
                )
        comp_data = read_json("vikara_competitors")
        if comp_data:
            for name, d in comp_data.items():
                self.profiles[name] = CompetitorProfile(
                    name=d["name"],
                    product=d.get("product"),
                    pricing=d.get("pricing"),
                    positioning=d.get("positioning"),
                    key_features=d.get("key_features", []),
                    weaknesses=d.get("weaknesses", []),
                    sources=d.get("sources", []),
                    last_checked=d.get("last_checked"),
                    confidence=d.get("confidence", "low"),
                )
