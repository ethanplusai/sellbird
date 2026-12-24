"""Vikara Marketing OS — SEO and Search Intelligence.

Keyword research, search-intent analysis, competitor keyword research,
content opportunity discovery, and landing-page SEO recommendations.

Does not become a social publishing platform. Organic social publishing
and routine creative production are separate projects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class KeywordOpportunity:
    keyword: str
    intent: str            # informational / navigational / commercial / transactional
    difficulty: str        # low / medium / high
    volume: Optional[str]
    opportunity: str       # why this is worth targeting
    product_id: str
    suggested_page: str    # landing page / feature page / comparison page / article


@dataclass
class SEOAuditResult:
    product_id: str
    product_name: str
    website: Optional[str]
    issues: list[str]
    recommendations: list[str]
    indexed_pages: Optional[int]
    organic_traffic: Optional[str]


class SEOIntel:
    """SEO research and recommendations. Read-only until connected to
    Google Search Console / Google Analytics 4."""

    def __init__(self):
        self.audits: dict[str, SEOAuditResult] = {}

    def keyword_research(
        self, product_id: str, product_name: str, seed_topics: list[str],
    ) -> list[KeywordOpportunity]:
        """Generate keyword opportunities from seed topics. These are
        hypotheses to validate with Search Console data, not guarantees."""
        opportunities = []
        for topic in seed_topics:
            opportunities.extend([
                KeywordOpportunity(
                    keyword=f"{topic} for {product_name.lower()}",
                    intent="commercial",
                    difficulty="medium",
                    volume=None,
                    opportunity=f"Direct product match for {topic}",
                    product_id=product_id,
                    suggested_page="landing page",
                ),
                KeywordOpportunity(
                    keyword=f"best {topic} tool 2026",
                    intent="commercial",
                    difficulty="high",
                    volume=None,
                    opportunity=f"Comparison page targeting {topic} buyers",
                    product_id=product_id,
                    suggested_page="comparison page",
                ),
                KeywordOpportunity(
                    keyword=f"how to {topic}",
                    intent="informational",
                    difficulty="low",
                    volume=None,
                    opportunity=f"Educational article capturing top-of-funnel",
                    product_id=product_id,
                    suggested_page="educational article",
                ),
            ])
        return opportunities

    def content_recommendations(self, product_id: str, product_name: str) -> list[str]:
        """Recommend content types to create (read-only)."""
        return [
            f"New landing page for {product_name}",
            f"Feature pages for {product_name}",
            f"Comparison page: {product_name} vs alternatives",
            f"Use-case articles for {product_name}",
            f"Educational content for {product_name} buyers",
            f"Documentation improvements for {product_name}",
        ]

    def audit(self, product_id: str, product_name: str, website: Optional[str]) -> SEOAuditResult:
        """Run an SEO audit. Without Search Console access, this is a
        structural checklist, not data-driven."""
        issues = []
        recommendations = []
        if not website:
            issues.append("No website URL registered for product.")
            recommendations.append("Register the product website URL.")
        else:
            recommendations.append(f"Verify {website} in Google Search Console.")
            recommendations.append("Check Core Web Vitals and mobile usability.")
            recommendations.append("Review indexed pages and crawl errors.")
        result = SEOAuditResult(
            product_id=product_id,
            product_name=product_name,
            website=website,
            issues=issues,
            recommendations=recommendations,
            indexed_pages=None,
            organic_traffic=None,
        )
        self.audits[product_id] = result
        return result
