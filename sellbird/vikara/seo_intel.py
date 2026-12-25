"""Vikara Marketing OS — SEO and Search Intelligence.

Keyword research, search-intent analysis, competitor keyword research,
content opportunity discovery, and landing-page SEO recommendations.

Includes a lightweight technical SEO crawler (httpx + BeautifulSoup) that
audits pages for title, meta description, H1, canonical, robots/noindex,
JSON-LD, image alt text, internal links, and status codes. Inspired by
Open SEO Crawler and SEO Audit Toolkit patterns, but dependency-free beyond
httpx/BeautifulSoup (both already Sellbird dependencies).

Does not become a social publishing platform. Organic social publishing
and routine creative production are separate projects.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urljoin, urlparse, urlunparse, urlsplit
import re

import httpx
from bs4 import BeautifulSoup

from sellbird.vikara.persistence import read_json, write_json


# --------------------------------------------------------------------------- #
# Data models
# --------------------------------------------------------------------------- #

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
class PageAudit:
    """SEO audit result for a single page."""

    url: str
    status_code: Optional[int]
    title: Optional[str]
    title_length: Optional[int]
    meta_description: Optional[str]
    meta_description_length: Optional[int]
    h1: Optional[str]
    h1_count: int
    canonical: Optional[str]
    robots_noindex: bool
    has_json_ld: bool
    images_missing_alt: int
    total_images: int
    internal_links: int
    external_links: int
    issues: list[str]
    recommendations: list[str]
    crawled_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "status_code": self.status_code,
            "title": self.title,
            "title_length": self.title_length,
            "meta_description": self.meta_description,
            "meta_description_length": self.meta_description_length,
            "h1": self.h1,
            "h1_count": self.h1_count,
            "canonical": self.canonical,
            "robots_noindex": self.robots_noindex,
            "has_json_ld": self.has_json_ld,
            "images_missing_alt": self.images_missing_alt,
            "total_images": self.total_images,
            "internal_links": self.internal_links,
            "external_links": self.external_links,
            "issues": self.issues,
            "recommendations": self.recommendations,
            "crawled_at": self.crawled_at,
        }


@dataclass
class SEOAuditResult:
    product_id: str
    product_name: str
    website: Optional[str]
    pages_audited: int
    pages_with_issues: int
    total_issues: int
    page_results: list[PageAudit]
    site_issues: list[str]
    site_recommendations: list[str]
    indexed_pages: Optional[int]
    organic_traffic: Optional[str]
    audited_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "website": self.website,
            "pages_audited": self.pages_audited,
            "pages_with_issues": self.pages_with_issues,
            "total_issues": self.total_issues,
            "page_results": [p.to_dict() for p in self.page_results],
            "site_issues": self.site_issues,
            "site_recommendations": self.site_recommendations,
            "indexed_pages": self.indexed_pages,
            "organic_traffic": self.organic_traffic,
            "audited_at": self.audited_at,
        }


# --------------------------------------------------------------------------- #
# Crawler
# --------------------------------------------------------------------------- #

class _SEOCrawler:
    """Lightweight technical SEO crawler.

    Crawls a website starting from the homepage, following internal links
    up to a page cap. For each page it records status code, title, meta
    description, H1, canonical, robots/noindex, JSON-LD, image alt coverage,
    and internal/external link counts.
    """

    DEFAULT_USER_AGENT = "VikaraSEO/1.0 (+https://vikara.com)"

    def __init__(
        self,
        base_url: str,
        max_pages: int = 50,
        timeout_seconds: float = 15.0,
        respect_robots: bool = True,
    ):
        self.base_url = base_url.rstrip("/")
        self.domain = urlparse(self.base_url).netloc
        self.scheme = urlparse(self.base_url).scheme or "https"
        self.max_pages = max_pages
        self.timeout = timeout_seconds
        self.respect_robots = respect_robots

        self.visited: set[str] = set()
        self.queue: list[str] = [self.base_url]
        self.results: list[PageAudit] = []
        self.site_issues: list[str] = []
        self.site_recommendations: list[str] = []

        self._robots_noindex_global: Optional[bool] = None
        self._sitemap_url: Optional[str] = None

    async def crawl(self) -> None:
        """Run the crawl. Respects max_pages and same-domain only.

        Fetches robots.txt, audits the homepage, extracts internal links,
        then concurrently audits linked pages up to max_pages using a
        semaphore to limit concurrency.
        """
        semaphore = asyncio.Semaphore(5)  # max 5 concurrent requests

        async with httpx.AsyncClient(
            headers={"User-Agent": self.DEFAULT_USER_AGENT},
            follow_redirects=True,
            timeout=self.timeout,
        ) as client:
            # Discover sitemap / robots
            if self.respect_robots:
                await self._fetch_robots(client)
            if self._sitemap_url is None:
                self._sitemap_url = f"{self.base_url}/sitemap.xml"

            # Audit the homepage first
            homepage = await self._audit_page_with_semaphore(
                semaphore, client, self.base_url
            )
            self.results.append(homepage)

            # Extract internal links from homepage to enqueue
            if homepage.status_code == 200:
                await self._enqueue_links(client, homepage.url)

            # Concurrently audit queued pages
            while self.queue and len(self.visited) < self.max_pages:
                batch = []
                while self.queue and len(batch) < 5 and len(self.visited) < self.max_pages:
                    url = self.queue.pop(0)
                    if url in self.visited or not self._is_same_domain(url):
                        continue
                    self.visited.add(url)
                    batch.append(url)

                if not batch:
                    break

                tasks = [
                    self._audit_page_with_semaphore(semaphore, client, url)
                    for url in batch
                ]
                pages = await asyncio.gather(*tasks, return_exceptions=True)

                for url, page in zip(batch, pages):
                    if isinstance(page, Exception):
                        page = PageAudit(
                            url=url, status_code=None, title=None,
                            title_length=None, meta_description=None,
                            meta_description_length=None, h1=None,
                            h1_count=0, canonical=None, robots_noindex=False,
                            has_json_ld=False, images_missing_alt=0,
                            total_images=0, internal_links=0,
                            external_links=0,
                            issues=[f"Failed to crawl: {page}"],
                            recommendations=["Check the URL is reachable."],
                        )
                    self.results.append(page)
                    if page.status_code == 200:
                        await self._enqueue_links(client, page.url)

    async def _fetch_robots(self, client: httpx.AsyncClient) -> None:
        """Fetch robots.txt to check for site-wide noindex and sitemap."""
        robots_url = f"{self.scheme}://{self.domain}/robots.txt"
        try:
            resp = await client.get(robots_url)
            if resp.status_code == 200:
                text = resp.text
                if "Disallow: /" in text:
                    self.site_issues.append(
                        "robots.txt disallows crawling of the entire site (Disallow: /)."
                    )
                # Extract sitemap reference
                for line in text.splitlines():
                    if line.lower().startswith("sitemap:"):
                        self._sitemap_url = line.split(":", 1)[1].strip()
                        break
        except Exception:
            pass  # robots.txt not found is not an error

    async def _audit_page_with_semaphore(
        self, semaphore: asyncio.Semaphore,
        client: httpx.AsyncClient, url: str,
    ) -> PageAudit:
        async with semaphore:
            return await self._audit_page(client, url)

    async def _enqueue_links(
        self, client: httpx.AsyncClient, page_url: str,
    ) -> None:
        """Fetch a page and enqueue its internal links for crawling."""
        try:
            resp = await client.get(page_url)
            if resp.status_code >= 400:
                return
            soup = BeautifulSoup(resp.text, "html.parser")
            for link in soup.find_all("a", href=True):
                href = str(link.get("href") or "")
                absolute = urljoin(page_url, href)
                normalized = self._normalize_url(absolute)
                if (
                    self._is_same_domain(normalized)
                    and normalized not in self.visited
                    and normalized not in self.queue
                ):
                    self.queue.append(normalized)
        except Exception:
            pass

    def _is_same_domain(self, url: str) -> bool:
        return urlparse(url).netloc == self.domain

    def _normalize_url(self, url: str) -> str:
        """Strip fragments and trailing slashes, default scheme to https."""
        parts = urlsplit(url)
        scheme = parts.scheme or self.scheme
        netloc = parts.netloc or self.domain
        path = parts.path or "/"
        if not path.endswith("/") and "." not in path.split("/")[-1]:
            path = path.rstrip("/") + "/"
        return urlunparse((scheme, netloc, path, parts.query, "", ""))

    async def _audit_page(
        self, client: httpx.AsyncClient, url: str,
    ) -> PageAudit:
        """Fetch and audit a single page with retry on transient errors."""
        issues: list[str] = []
        recommendations: list[str] = []

        # Retry up to 3 times on transient network errors
        last_error: Optional[Exception] = None
        for attempt in range(3):
            try:
                resp = await client.get(url)
                break
            except httpx.RequestError as e:
                last_error = e
                if attempt < 2:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
        else:
            # All retries exhausted
            return PageAudit(
                url=url, status_code=None, title=None, title_length=None,
                meta_description=None, meta_description_length=None,
                h1=None, h1_count=0, canonical=None, robots_noindex=False,
                has_json_ld=False, images_missing_alt=0, total_images=0,
                internal_links=0, external_links=0,
                issues=[f"Request failed after 3 retries: {last_error}"],
                recommendations=["Verify the URL is reachable and the server responds."],
            )

        status_code = resp.status_code
        html = resp.text

        if status_code >= 400:
            issues.append(f"HTTP {status_code} — page not reachable.")
            recommendations.append("Fix or remove links to this URL; return 200 or 410.")
            return PageAudit(
                url=url, status_code=status_code, title=None, title_length=None,
                meta_description=None, meta_description_length=None,
                h1=None, h1_count=0, canonical=None,
                robots_noindex=False, has_json_ld=False,
                images_missing_alt=0, total_images=0,
                internal_links=0, external_links=0,
                issues=issues, recommendations=recommendations,
            )

        soup = BeautifulSoup(html, "html.parser")

        # Title
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else None
        title_length = len(title) if title else None
        if not title:
            issues.append("Missing <title> tag.")
            recommendations.append("Add a descriptive <title> (50-60 characters).")
        elif title_length and title_length > 60:
            issues.append(f"<title> too long ({title_length} chars, recommended ≤60).")
            recommendations.append("Shorten the <title> to 60 characters or fewer.")
        elif title_length and title_length < 30:
            issues.append(f"<title> too short ({title_length} chars).")
            recommendations.append("Expand the <title> to at least 30 characters.")

        # Meta description
        meta_desc_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
        meta_desc = str(meta_desc_tag.get("content") or "") if meta_desc_tag else None
        meta_desc_length = len(meta_desc) if meta_desc else None
        if not meta_desc:
            issues.append("Missing meta description.")
            recommendations.append("Add a meta description (120-160 characters).")
        elif meta_desc_length and meta_desc_length > 160:
            issues.append(f"Meta description too long ({meta_desc_length} chars, recommended ≤160).")
            recommendations.append("Shorten the meta description to 160 characters or fewer.")

        # H1
        h1_tags = soup.find_all("h1")
        h1 = h1_tags[0].get_text(strip=True) if h1_tags else None
        h1_count = len(h1_tags)
        if h1_count == 0:
            issues.append("Missing <h1> heading.")
            recommendations.append("Add exactly one <h1> per page.")
        elif h1_count > 1:
            issues.append(f"Multiple <h1> tags ({h1_count}).")
            recommendations.append("Use one <h1> and demote others to <h2>/<h3>.")

        # Canonical
        canonical_tag = soup.find("link", attrs={"rel": re.compile("^canonical$", re.I)})
        canonical = str(canonical_tag.get("href") or "") if canonical_tag else None
        canonical = canonical or None
        if not canonical:
            issues.append("Missing canonical link.")
            recommendations.append("Add a self-referencing <link rel='canonical'>.")

        # Robots noindex
        robots_tag = soup.find("meta", attrs={"name": re.compile("^robots$", re.I)})
        robots_content = str(robots_tag.get("content") or "") if robots_tag else ""
        robots_noindex = "noindex" in robots_content.lower()
        if robots_noindex:
            issues.append("Page has robots noindex — will not appear in search results.")
            recommendations.append("Remove noindex if this page should be indexed.")

        # JSON-LD
        json_ld = soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)})
        has_json_ld = len(json_ld) > 0
        if not has_json_ld:
            recommendations.append("Add JSON-LD structured data for rich results.")

        # Images without alt
        images = soup.find_all("img")
        images_missing_alt = sum(1 for img in images if not img.get("alt"))
        if images_missing_alt > 0:
            issues.append(f"{images_missing_alt} of {len(images)} images missing alt text.")
            recommendations.append("Add descriptive alt text to all images.")

        # Internal / external links
        internal_links = 0
        external_links = 0
        for link in soup.find_all("a", href=True):
            href_val = link.get("href")
            href = str(href_val) if href_val is not None else ""
            absolute = urljoin(url, href)
            parsed = urlparse(absolute)
            if parsed.netloc == self.domain or not parsed.netloc:
                internal_links += 1
            else:
                external_links += 1

        return PageAudit(
            url=url,
            status_code=status_code,
            title=title,
            title_length=title_length,
            meta_description=meta_desc,
            meta_description_length=meta_desc_length,
            h1=h1,
            h1_count=h1_count,
            canonical=canonical,
            robots_noindex=robots_noindex,
            has_json_ld=has_json_ld,
            images_missing_alt=images_missing_alt,
            total_images=len(images),
            internal_links=internal_links,
            external_links=external_links,
            issues=issues,
            recommendations=recommendations,
        )


# --------------------------------------------------------------------------- #
# SEOIntel — public API
# --------------------------------------------------------------------------- #

class SEOIntel:
    """SEO research and recommendations.

    Runs a lightweight technical crawl of each product website and produces
    per-page audit results plus site-wide recommendations. All data is
    persisted to JSON under data/vikara/.
    """

    def __init__(self):
        self.audits: dict[str, SEOAuditResult] = {}
        self._load()

    # ------------------------------------------------------------------ #
    # Keyword research
    # ------------------------------------------------------------------ #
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
                KeywordOpportunity(
                    keyword=f"{topic} alternative",
                    intent="commercial",
                    difficulty="medium",
                    volume=None,
                    opportunity=f"Capture users looking for alternatives in {topic}",
                    product_id=product_id,
                    suggested_page="comparison page",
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

    # ------------------------------------------------------------------ #
    # Website audit (real crawl)
    # ------------------------------------------------------------------ #
    def audit(
        self, product_id: str, product_name: str, website: Optional[str],
        max_pages: int = 50,
    ) -> SEOAuditResult:
        """Run a technical SEO audit of the product website.

        Crawls up to max_pages pages and reports per-page issues plus
        site-wide recommendations. Without Google Search Console access,
        indexed_pages and organic_traffic are reported as unknown.
        """
        if not website:
            result = SEOAuditResult(
                product_id=product_id,
                product_name=product_name,
                website=None,
                pages_audited=0,
                pages_with_issues=0,
                total_issues=0,
                page_results=[],
                site_issues=["No website URL registered for product."],
                site_recommendations=["Register the product website URL."],
                indexed_pages=None,
                organic_traffic=None,
            )
            self.audits[product_id] = result
            self._persist(product_id)
            return result

        crawler = _SEOCrawler(base_url=website, max_pages=max_pages)
        import asyncio
        asyncio.run(crawler.crawl())

        page_results = crawler.results
        pages_with_issues = sum(1 for p in page_results if p.issues)
        total_issues = sum(len(p.issues) for p in page_results)

        # Site-wide issues and recommendations
        site_issues = list(crawler.site_issues)
        site_recommendations = list(crawler.site_recommendations)

        # Aggregate common issues
        missing_title = [p.url for p in page_results if not p.title]
        missing_meta = [p.url for p in page_results if not p.meta_description]
        missing_h1 = [p.url for p in page_results if p.h1_count == 0]
        noindex_pages = [p.url for p in page_results if p.robots_noindex]
        missing_alt = [p.url for p in page_results if p.images_missing_alt > 0]
        missing_canonical = [p.url for p in page_results if not p.canonical]

        if missing_title:
            site_issues.append(f"{len(missing_title)} page(s) missing <title>.")
            site_recommendations.append("Add <title> to all pages.")
        if missing_meta:
            site_issues.append(f"{len(missing_meta)} page(s) missing meta description.")
            site_recommendations.append("Add meta descriptions to all pages.")
        if missing_h1:
            site_issues.append(f"{len(missing_h1)} page(s) missing <h1>.")
            site_recommendations.append("Add one <h1> per page.")
        if noindex_pages:
            site_issues.append(f"{len(noindex_pages)} page(s) blocked by robots noindex.")
            site_recommendations.append("Remove noindex from pages that should appear in search.")
        if missing_alt:
            site_issues.append(f"{len(missing_alt)} page(s) have images without alt text.")
            site_recommendations.append("Add alt text to all images.")
        if missing_canonical:
            site_issues.append(f"{len(missing_canonical)} page(s) missing canonical tag.")
            site_recommendations.append("Add self-referencing canonical tags.")

        # Title length issues
        long_titles = [p.url for p in page_results if p.title_length and p.title_length > 60]
        if long_titles:
            site_issues.append(f"{len(long_titles)} page(s) have titles over 60 characters.")
            site_recommendations.append("Shorten titles to 60 characters or fewer.")

        # Meta description length
        long_metas = [p.url for p in page_results if p.meta_description_length and p.meta_description_length > 160]
        if long_metas:
            site_issues.append(f"{len(long_metas)} page(s) have meta descriptions over 160 characters.")
            site_recommendations.append("Shorten meta descriptions to 160 characters or fewer.")

        if not site_issues:
            site_recommendations.append("No major technical SEO issues found. Continue monitoring.")

        result = SEOAuditResult(
            product_id=product_id,
            product_name=product_name,
            website=website,
            pages_audited=len(page_results),
            pages_with_issues=pages_with_issues,
            total_issues=total_issues,
            page_results=page_results,
            site_issues=site_issues,
            site_recommendations=site_recommendations,
            indexed_pages=None,
            organic_traffic=None,
        )
        self.audits[product_id] = result
        self._persist(product_id)
        return result

    def get_audit(self, product_id: str) -> Optional[SEOAuditResult]:
        return self.audits.get(product_id)

    # ------------------------------------------------------------------ #
    # Keyword cannibalization (query overlap)
    # ------------------------------------------------------------------ #
    def find_cannibalization(
        self, product_id: str, keyword_to_pages: dict[str, list[str]],
    ) -> list[dict]:
        """Find keywords that rank for multiple pages (cannibalization).

        keyword_to_pages maps a keyword to the list of URLs that target it.
        Returns a list of cannibalization flags.
        """
        flags = []
        for keyword, pages in keyword_to_pages.items():
            if len(pages) > 1:
                flags.append({
                    "keyword": keyword,
                    "pages": pages,
                    "issue": f"Keyword '{keyword}' targeted by {len(pages)} pages — potential cannibalization.",
                    "recommendation": "Consolidate into one canonical page or differentiate targeting.",
                })
        return flags

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _load(self) -> None:
        data = read_json("vikara_seo_audits")
        if data:
            for pid, d in data.items():
                pages = [
                    PageAudit(**pd) for pd in d.pop("page_results", [])
                ]
                self.audits[pid] = SEOAuditResult(
                    page_results=pages, **d
                )

    def _persist(self, product_id: str) -> None:
        data = {}
        for pid, audit in self.audits.items():
            d = audit.to_dict()
            data[pid] = d
        write_json("vikara_seo_audits", data)


# --------------------------------------------------------------------------- #
# Marketingskills SEO Audit Framework enhancements
# --------------------------------------------------------------------------- #

@dataclass
class SEOFinding:
    """A single SEO finding following marketingskills seo-audit output format."""

    issue: str
    impact: str          # High / Medium / Low
    evidence: str        # How it was found
    fix: str             # Specific recommendation
    priority: int        # 1-5 (1 = critical)

    def to_dict(self) -> dict:
        return {
            "issue": self.issue,
            "impact": self.impact,
            "evidence": self.evidence,
            "fix": self.fix,
            "priority": self.priority,
        }


@dataclass
class SEOAuditReport:
    """Full SEO audit report following marketingskills seo-audit output format."""

    product_id: str
    product_name: str
    website: Optional[str]
    executive_summary: str
    top_priority_issues: list[str]
    quick_wins: list[str]
    technical_findings: list[SEOFinding]
    on_page_findings: list[SEOFinding]
    content_findings: list[SEOFinding]
    prioritized_action_plan: list[str]
    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "website": self.website,
            "executive_summary": self.executive_summary,
            "top_priority_issues": self.top_priority_issues,
            "quick_wins": self.quick_wins,
            "technical_findings": [f.to_dict() for f in self.technical_findings],
            "on_page_findings": [f.to_dict() for f in self.on_page_findings],
            "content_findings": [f.to_dict() for f in self.content_findings],
            "prioritized_action_plan": self.prioritized_action_plan,
            "generated_at": self.generated_at,
        }


class SEOAuditFramework:
    """SEO audit framework adapted from marketingskills seo-audit skill.

    Priority order:
    1. Crawlability & Indexation (can Google find and index it?)
    2. Technical Foundations (is the site fast and functional?)
    3. On-Page Optimization (is content optimized?)
    4. Content Quality (does it deserve to rank?)
    5. Authority & Links (does it have credibility?)
    """

    # Schema markup detection limitation from marketingskills
    SCHEMA_LIMITATION_NOTE = (
        "web_fetch and curl cannot reliably detect structured data / schema markup. "
        "Many CMS plugins inject JSON-LD via client-side JavaScript. "
        "To accurately check for schema markup, use a browser tool, "
        "Google Rich Results Test, Screaming Frog, or Firecrawl."
    )

    def __init__(self):
        pass

    def audit_priority_order(self) -> list[str]:
        """Return the marketingskills audit priority order."""
        return [
            "1. Crawlability & Indexation — can Google find and index it?",
            "2. Technical Foundations — is the site fast and functional?",
            "3. On-Page Optimization — is content optimized?",
            "4. Content Quality — does it deserve to rank?",
            "5. Authority & Links — does it have credibility?",
        ]

    def saas_common_issues(self) -> list[str]:
        """Common SEO issues for SaaS/product sites (from marketingskills)."""
        return [
            "Product pages lack content depth",
            "Blog not integrated with product pages",
            "Missing comparison/alternative pages",
            "Feature pages thin on content",
            "No glossary/educational content",
        ]

    def international_seo_checks(self) -> list[str]:
        """International SEO checklist items."""
        return [
            "Hreflang errors (missing return tags, invalid codes, no self-reference)",
            "Canonical conflicting with hreflang (cross-locale canonical suppresses indexing)",
            "Thin locale pages dragging down site-wide quality signal",
            "Only boilerplate translated, main content identical across locales",
            "Unmatched locale users lack an intentional fallback (consider x-default)",
            "Sitemap missing hreflang alternates or missing reciprocal entries",
            "IP-based redirects hiding content from Googlebot",
        ]

    def build_report(
        self, product_id: str, product_name: str, website: Optional[str],
        crawl_result: SEOAuditResult,
    ) -> SEOAuditReport:
        """Build a structured SEO audit report from crawl results.

        Follows marketingskills seo-audit output format:
        - Executive Summary
        - Technical SEO Findings (with impact, evidence, fix, priority)
        - On-Page SEO Findings
        - Content Findings
        - Prioritized Action Plan
        """
        technical_findings: list[SEOFinding] = []
        on_page_findings: list[SEOFinding] = []
        content_findings: list[SEOFinding] = []
        top_priority: list[str] = []
        quick_wins: list[str] = []
        action_plan: list[str] = []

        # Process page-level issues into findings
        for page in crawl_result.page_results:
            for issue in page.issues:
                impact = "Medium"
                priority = 3
                if "noindex" in issue.lower() or "404" in issue.lower() or "HTTP" in issue:
                    impact = "High"
                    priority = 1
                    top_priority.append(f"{page.url}: {issue}")
                elif "missing" in issue.lower() and ("title" in issue.lower() or "h1" in issue.lower()):
                    impact = "High"
                    priority = 2
                    top_priority.append(f"{page.url}: {issue}")
                elif "missing" in issue.lower() and ("meta description" in issue.lower() or "canonical" in issue.lower() or "alt" in issue.lower()):
                    impact = "Medium"
                    priority = 3
                    quick_wins.append(f"{page.url}: {issue}")

                finding = SEOFinding(
                    issue=issue,
                    impact=impact,
                    evidence=f"Found on {page.url} (HTTP {page.status_code})",
                    fix=self._suggest_fix(issue),
                    priority=priority,
                )
                if "title" in issue.lower() or "meta" in issue.lower() or "h1" in issue.lower() or "canonical" in issue.lower() or "alt" in issue.lower():
                    on_page_findings.append(finding)
                else:
                    technical_findings.append(finding)

        # Site-wide issues
        for issue in crawl_result.site_issues:
            impact = "High" if "No website" in issue or "disallows" in issue else "Medium"
            priority = 1 if "No website" in issue else 3
            finding = SEOFinding(
                issue=issue,
                impact=impact,
                evidence="Site-wide audit",
                fix=self._suggest_fix(issue),
                priority=priority,
            )
            technical_findings.append(finding)

        # Build executive summary
        total_issues = crawl_result.total_issues
        high_count = sum(1 for f in technical_findings + on_page_findings + content_findings if f.impact == "High")
        executive_summary = (
            f"SEO audit of {product_name} ({website or 'no website registered'}). "
            f"{crawl_result.pages_audited} page(s) audited, "
            f"{crawl_result.pages_with_issues} page(s) with issues, "
            f"{total_issues} total issue(s). {high_count} high-impact issue(s) require immediate attention."
        )

        # Build action plan (priority order from marketingskills)
        action_plan = self.audit_priority_order()
        if top_priority:
            action_plan.insert(0, f"CRITICAL: Fix {len(top_priority)} high-priority issue(s): " + "; ".join(top_priority[:3]))
        if quick_wins:
            action_plan.append(f"Quick wins: {len(quick_wins)} easy fixes (meta descriptions, alt text, canonical tags).")
        action_plan.append("After foundations are sound, target pages ranking in positions 8-20 for rankings push.")
        action_plan.append("SaaS-specific: add content depth to product pages, comparison/alternative pages, glossary/educational content.")

        return SEOAuditReport(
            product_id=product_id,
            product_name=product_name,
            website=website,
            executive_summary=executive_summary,
            top_priority_issues=top_priority,
            quick_wins=quick_wins,
            technical_findings=technical_findings,
            on_page_findings=on_page_findings,
            content_findings=content_findings,
            prioritized_action_plan=action_plan,
        )

    def _suggest_fix(self, issue: str) -> str:
        """Suggest a fix for a given issue."""
        issue_lower = issue.lower()
        if "title" in issue_lower and "missing" in issue_lower:
            return "Add a descriptive <title> tag (50-60 characters)."
        if "title" in issue_lower and ("too long" in issue_lower or "too short" in issue_lower):
            return "Adjust <title> length to 30-60 characters."
        if "meta description" in issue_lower and "missing" in issue_lower:
            return "Add a meta description (120-160 characters)."
        if "meta description" in issue_lower and "too long" in issue_lower:
            return "Shorten meta description to 160 characters or fewer."
        if "<h1>" in issue_lower and "missing" in issue_lower:
            return "Add exactly one <h1> heading per page."
        if "multiple <h1>" in issue_lower:
            return "Use one <h1> and demote others to <h2>/<h3>."
        if "canonical" in issue_lower and "missing" in issue_lower:
            return "Add a self-referencing <link rel='canonical'>."
        if "noindex" in issue_lower:
            return "Remove robots noindex if this page should appear in search results."
        if "alt text" in issue_lower:
            return "Add descriptive alt text to all images."
        if "http 400" in issue_lower or "not reachable" in issue_lower:
            return "Fix or remove links to this URL; return 200 or 410."
        if "robots.txt disallows" in issue_lower:
            return "Update robots.txt to allow crawling of the site."
        return "Review and resolve based on audit evidence."

