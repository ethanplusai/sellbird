"""Vikara Marketing OS — Permission-Based Email Marketing.

Drafts, segments, and prepares email campaigns for Brevo. Sending requires
explicit approval. Central Vikara marketing identity with product-specific
Reply-To addresses.

Enhancements inspired by Inboxy (open-source email marketing platform):
- Personalization tokens ([Name,fallback=], [Email], [Company], etc.)
- UTM query parameters on all links
- A/B subject line variants
- Plain-text version generation
- Link checking (broken link detection)
- Campaign scheduling recommendations

Never treats email opens as reliable proof of engagement (privacy features
distort open tracking). Respects consent, suppression, and unsubscribe rules.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlencode, urlparse, urlunparse, parse_qsl
import re
import html

from sellbird.vikara.persistence import read_json, write_json
from sellbird.vikara.spam_guardrails import SpamGuardrails


@dataclass
class EmailProfile:
    product_id: str
    product_name: str
    reply_to: Optional[str] = None
    consent_status: str = "unknown"   # opted_in / opted_out / unknown
    suppression_count: int = 0


@dataclass
class EmailCampaignDraft:
    id: str
    product_id: str
    product_name: str
    campaign_type: str                 # announcement / promotion / onboarding / retention / education
    segment: str
    subject_line: str
    subject_line_b: Optional[str]      # A/B variant
    preview_text: Optional[str]
    body_html: str                     # HTML body (with UTM params applied)
    body_text: str                     # plain-text version
    reply_to: Optional[str]
    cta: Optional[str]
    utm_source: str
    utm_medium: str = "email"
    utm_campaign: Optional[str] = None
    links_checked: list[dict] = field(default_factory=list)  # url, status, broken
    requires_approval: bool = True
    status: str = "draft"              # draft / approved / sent / rejected / failed


class BrevoEmailPlanner:
    """Prepares permission-based email campaigns. Never sends without
    explicit approval. Uses Brevo via native integration (not configured
    yet — intelligence-only until connected)."""

    CENTRAL_SENDER_NAME = "Vikara Marketing"
    CENTRAL_SENDER_ADDRESS = "campaigns@vikara.com"  # pending domain purchase + auth

    # Personalization tokens supported in drafts
    TOKENS = {
        "name": "Recipient first name",
        "email": "Recipient email address",
        "company": "Recipient company",
        "product": "Product being promoted",
        "signup_date": "Date the recipient signed up",
    }

    def __init__(self):
        self.profiles: dict[str, EmailProfile] = {}
        self.drafts: dict[str, EmailCampaignDraft] = {}
        self._counter = 0
        self.guardrails = SpamGuardrails()
        self._load()

    # ------------------------------------------------------------------ #
    # Product profiles
    # ------------------------------------------------------------------ #
    def register_product_profile(
        self, product_id: str, product_name: str, reply_to: Optional[str] = None,
    ) -> EmailProfile:
        profile = EmailProfile(
            product_id=product_id,
            product_name=product_name,
            reply_to=reply_to,
        )
        self.profiles[product_id] = profile
        return profile

    # ------------------------------------------------------------------ #
    # Personalization
    # ------------------------------------------------------------------ #
    def apply_tokens(self, text: str, product_id: str, recipient: Optional[dict] = None) -> str:
        """Replace personalization tokens in email text.

        Supported tokens: [Name,fallback=Friend], [Email], [Company],
        [Product], [SignupDate]. Recipient is a dict with matching keys.
        Falls back to the fallback value or empty string.
        """
        recipient = recipient or {}
        product = self.profiles.get(product_id)

        def replacer(match: re.Match) -> str:
            token = match.group(1)
            if "," in token:
                key, fallback = token.split(",", 1)
                key = key.strip()
                fallback = fallback.replace("fallback=", "").strip()
            else:
                key = token.strip()
                fallback = ""

            key_lower = key.lower()
            if key_lower == "product" and product:
                return recipient.get(key, product.product_name or fallback)
            if recipient and key in recipient:
                return str(recipient[key])
            return fallback

        return re.sub(r"\[([^\]]+)\]", replacer, text)

    # ------------------------------------------------------------------ #
    # UTM parameters
    # ------------------------------------------------------------------ #
    def add_utm_params(self, url: str, utm_source: str, utm_medium: str = "email",
                       utm_campaign: Optional[str] = None) -> str:
        """Append UTM tracking parameters to a URL."""
        parsed = urlparse(url)
        params = dict(parse_qsl(parsed.query))
        params["utm_source"] = utm_source
        params["utm_medium"] = utm_medium
        if utm_campaign:
            params["utm_campaign"] = utm_campaign
        new_query = urlencode(params)
        return urlunparse((parsed.scheme, parsed.netloc, parsed.path,
                           parsed.params, new_query, parsed.fragment))

    def apply_utm_to_html(self, html_body: str, utm_source: str, utm_medium: str,
                          utm_campaign: Optional[str] = None) -> str:
        """Add UTM params to all <a href> links in HTML body."""
        def replacer(match: re.Match) -> str:
            full_tag = match.group(0)
            href_match = re.search(r'href=["\']([^"\']+)["\']', full_tag)
            if href_match:
                original_url = href_match.group(1)
                tracked = self.add_utm_params(original_url, utm_source, utm_medium, utm_campaign)
                return full_tag.replace(original_url, tracked, 1)
            return full_tag
        return re.sub(r'<a\s+[^>]*href=["\'][^"\']+["\'][^>]*>', replacer, html_body)

    # ------------------------------------------------------------------ #
    # Plain-text generation
    # ------------------------------------------------------------------ #
    def html_to_text(self, html_body: str) -> str:
        """Convert HTML email body to plain text."""
        text = re.sub(r"<script.*?</script>", "", html_body, flags=re.DOTALL | re.I)
        text = re.sub(r"<style.*?</style>", "", text, flags=re.DOTALL | re.I)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
        text = re.sub(r"</p>|</div>|</h[1-6]>", "\n", text, flags=re.I)
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    # ------------------------------------------------------------------ #
    # Link checking
    # ------------------------------------------------------------------ #
    def extract_links(self, html_body: str) -> list[str]:
        """Extract all URLs from <a href> tags."""
        return re.findall(r'href=["\']([^"\']+)["\']', html_body)

    def check_links(self, html_body: str, timeout: float = 10.0) -> list[dict]:
        """Check all links in the email body for broken links.

        Returns a list of {url, status_code, broken} dicts.
        Uses httpx HEAD requests where possible, falling back to GET.
        Safe to call from both sync and async contexts.
        """
        import httpx
        import asyncio

        urls = self.extract_links(html_body)

        async def _check_one(client: httpx.AsyncClient, url: str) -> dict:
            if not url.startswith(("http://", "https://")):
                return {"url": url, "status_code": None, "broken": True,
                        "reason": "non-http link"}
            try:
                resp = await client.head(url)
                if resp.status_code >= 400:
                    resp = await client.get(url)
                return {
                    "url": url,
                    "status_code": resp.status_code,
                    "broken": resp.status_code >= 400,
                }
            except Exception as e:
                return {"url": url, "status_code": None, "broken": True,
                        "reason": str(e)}

        async def _check_all() -> list[dict]:
            async with httpx.AsyncClient(
                follow_redirects=True, timeout=timeout,
                headers={"User-Agent": "VikaraEmail/1.0 link-check"},
            ) as client:
                tasks = [_check_one(client, url) for url in urls]
                return await asyncio.gather(*tasks, return_exceptions=False)

        # Use asyncio.run() if no event loop is running; otherwise run in a
        # worker thread to avoid "asyncio.run() cannot be called from a
        # running event loop" errors.
        try:
            asyncio.get_running_loop()
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _check_all())
                return future.result(timeout=timeout * max(len(urls), 1) + 10)
        except RuntimeError:
            return asyncio.run(_check_all())

    # ------------------------------------------------------------------ #
    # Draft campaign
    # ------------------------------------------------------------------ #
    def draft_campaign(
        self, product_id: str, product_name: str, campaign_type: str,
        segment: str, subject_line: str, body_html: str,
        reply_to: Optional[str] = None, cta: Optional[str] = None,
        preview_text: Optional[str] = None,
        subject_line_b: Optional[str] = None,
        utm_campaign: Optional[str] = None,
        apply_utm: bool = True,
        check_links: bool = True,
    ) -> EmailCampaignDraft:
        """Draft a campaign. Status is draft until approved.

        Applies UTM params to links, generates plain-text version,
        and optionally checks links for breakage.
        """
        self._counter += 1
        draft_id = f"email-{self._counter:06d}"
        utm_source = product_id.replace("_", " ")
        utm_campaign = utm_campaign or f"{campaign_type}-{product_id}"

        # Apply UTM params to all links
        if apply_utm:
            body_html = self.apply_utm_to_html(body_html, utm_source, "email", utm_campaign)

        # Generate plain-text version
        body_text = self.html_to_text(body_html)

        # Link check
        links_checked = []
        if check_links:
            links_checked = self.check_links(body_html)

        draft = EmailCampaignDraft(
            id=draft_id,
            product_id=product_id,
            product_name=product_name,
            campaign_type=campaign_type,
            segment=segment,
            subject_line=subject_line,
            subject_line_b=subject_line_b,
            preview_text=preview_text,
            body_html=body_html,
            body_text=body_text,
            reply_to=reply_to,
            cta=cta,
            utm_source=utm_source,
            utm_campaign=utm_campaign,
            links_checked=links_checked,
        )
        self.drafts[f"email-{self._counter:06d}"] = draft
        self._persist()
        return draft

    # ------------------------------------------------------------------ #
    # Draft lifecycle
    # ------------------------------------------------------------------ #
    def list_drafts(self, status: Optional[str] = None) -> list[EmailCampaignDraft]:
        results = list(self.drafts.values())
        if status:
            results = [d for d in results if d.status == status]
        return sorted(results, key=lambda d: id(d), reverse=True)

    def approve_draft(self, draft_id: str) -> EmailCampaignDraft:
        d = self.drafts.get(draft_id)
        if not d:
            raise KeyError(f"Draft {draft_id} not found")
        if d.status != "draft":
            raise ValueError(f"Draft {draft_id} is {d.status}, not draft")
        # Re-check links before approval
        d.links_checked = self.check_links(d.body_html)
        broken = [l for l in d.links_checked if l.get("broken")]
        if broken:
            raise ValueError(
                f"Cannot approve: {len(broken)} broken link(s) found. "
                "Fix links before approving."
            )
        d.status = "approved"
        self._persist()
        return d

    def reject_draft(self, draft_id: str, reason: str = "") -> EmailCampaignDraft:
        d = self.drafts.get(draft_id)
        if not d:
            raise KeyError(f"Draft {draft_id} not found")
        d.status = "rejected"
        self._persist()
        return d

    # ------------------------------------------------------------------ #
    # Send campaign (full autonomy mode — guardrails enforced)
    # ------------------------------------------------------------------ #
    def send_campaign(
        self,
        draft_id: str,
        recipients: list[dict],
        sender_name: str = "Vikara Marketing",
        sender_email: str = "victorikaraoha23@gmail.com",
    ) -> dict:
        """Send an email campaign to a list of recipients.

        Each recipient is individually vetted through the anti-spam
        guardrails before sending. Returns a dict with sent, skipped,
        and error counts plus per-recipient results.

        WARNING: Sending cold email from a personal Gmail address is
        high-risk. Gmail can suspend your account if you get spam
        complaints or high bounce rates. Use only with explicit consent
        and personalized messages.

        Requires BREVO_API_KEY in environment or .env.
        """
        import httpx
        import asyncio
        import time as time_module

        api_key = __import__("os").environ.get("BREVO_API_KEY")
        if not api_key:
            return {
                "sent": 0,
                "skipped": 0,
                "errors": 1,
                "error": "BREVO_API_KEY not configured",
                "results": [],
            }

        draft = self.drafts.get(draft_id)
        if not draft:
            raise KeyError(f"Draft {draft_id} not found")
        if draft.status != "approved":
            raise ValueError(
                f"Draft {draft_id} is {draft.status}, not approved"
            )

        results: list[dict] = []
        sent_count = 0
        skipped_count = 0
        error_count = 0

        headers = {
            "api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        async def _send_one(client: httpx.AsyncClient, recipient: dict) -> dict:
            email = recipient.get("email", "")
            recipient_name = recipient.get("first_name") or recipient.get("name", "")
            recipient_company = recipient.get("company", "")

            # Run guardrails
            guard = self.guardrails.check_send(
                product_id=draft.product_id,
                recipient_email=email,
                subject_line=draft.subject_line,
                body_html=draft.body_html,
                body_text=draft.body_text,
                recipient_name=recipient_name,
                recipient_company=recipient_company,
            )

            if not guard.allowed:
                self.guardrails.persist()
                return {
                    "email": email,
                    "status": "skipped",
                    "reason": guard.blocked_reason,
                    "warnings": guard.warnings,
                }

            # Apply personalization tokens
            personalized_html = self.apply_tokens(
                draft.body_html, draft.product_id, recipient
            )
            personalized_text = self.apply_tokens(
                draft.body_text or "", draft.product_id, recipient
            )

            # Build Brevo transactional email payload
            payload = {
                "to": [{"email": email, "name": recipient_name or ""}],
                "headers": {
                    "List-Unsubscribe": f"<https://citable.ai/unsubscribe?email={email}>",
                    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
                },
                "htmlContent": personalized_html,
                "textContent": personalized_text or "",
                "subject": draft.subject_line,
                "replyTo": {
                    "email": draft.reply_to or sender_email,
                    "name": sender_name,
                },
            }

            try:
                resp = await client.post(
                    "https://api.brevo.com/v3/smtp/email",
                    headers=headers,
                    json=payload,
                    timeout=30.0,
                )
                if resp.status_code in (200, 201):
                    self.guardrails.record_send(
                        product_id=draft.product_id,
                        recipient_email=email,
                        success=True,
                    )
                    return {
                        "email": email,
                        "status": "sent",
                        "message_id": resp.json().get("messageId", ""),
                    }
                else:
                    # Treat 4xx/5xx as a potential bounce/reputation issue
                    self.guardrails.record_send(
                        product_id=draft.product_id,
                        recipient_email=email,
                        success=False,
                        bounced=True,
                    )
                    return {
                        "email": email,
                        "status": "error",
                        "reason": f"HTTP {resp.status_code}: {resp.text[:200]}",
                    }
            except Exception as e:
                return {"email": email, "status": "error", "reason": str(e)}

        async def _send_all():
            async with httpx.AsyncClient(timeout=60.0) as client:
                tasks = [
                    _send_one(client, r) for r in recipients
                ]
                return await asyncio.gather(*tasks, return_exceptions=False)

        try:
            results = asyncio.run(_send_all())
        except RuntimeError:
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _send_all())
                results = future.result(timeout=60.0 * max(len(recipients), 1) + 30)

        # Count results
        for r in results:
            if r["status"] == "sent":
                sent_count += 1
            elif r["status"] == "skipped":
                skipped_count += 1
            else:
                error_count += 1

        # Persist guardrail state after all sends
        self.guardrails.persist()

        return {
            "sent": sent_count,
            "skipped": skipped_count,
            "errors": error_count,
            "total": len(recipients),
            "results": results,
        }

    # ------------------------------------------------------------------ #
    # Consent / suppression
    # ------------------------------------------------------------------ #
    def check_consent(self, product_id: str) -> dict:
        """Return consent/suppression status for a product's contacts."""
        profile = self.profiles.get(product_id)
        return {
            "product_id": product_id,
            "product_name": profile.product_name if profile else None,
            "consent_status": profile.consent_status if profile else "unknown",
            "suppression_count": profile.suppression_count if profile else 0,
            "note": "Verify Brevo connection before sending.",
        }

    def recommend_segmentation(self, product_id: str) -> list[str]:
        """Recommended segments for a product (read-only)."""
        return [
            "Product interest: " + product_id,
            "Subscription status: active / trial / lapsed",
            "Lifecycle stage: new / onboarded / inactive",
            "Engagement level: engaged / dormant",
            "Signup source: organic / paid / referral / cold_outreach",
            "Consent status: opted_in / opted_out",
        ]

    # ------------------------------------------------------------------ #
    # A/B test recommendation
    # ------------------------------------------------------------------ #
    def recommend_ab_test(self, draft_id: str) -> dict:
        """Recommend A/B test variables for a draft."""
        d = self.drafts.get(draft_id)
        if not d:
            raise KeyError(f"Draft {draft_id} not found")
        return {
            "draft_id": draft_id,
            "subject_line_a": d.subject_line,
            "subject_line_b": d.subject_line_b or "Generate a shorter, benefit-led variant",
            "test_variable": "subject_line",
            "recommendation": (
                "Test subject_line_a vs subject_line_b on a 10% sample, "
                "then send the winner to the remaining 90%."
            ),
        }

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _persist(self) -> None:
        write_json(
            "vikara_email_drafts",
            {did: {
                "id": d.id,
                "product_id": d.product_id,
                "product_name": d.product_name,
                "campaign_type": d.campaign_type,
                "segment": d.segment,
                "subject_line": d.subject_line,
                "subject_line_b": d.subject_line_b,
                "preview_text": d.preview_text,
                "body_html": d.body_html,
                "body_text": d.body_text,
                "reply_to": d.reply_to,
                "cta": d.cta,
                "utm_source": d.utm_source,
                "utm_medium": d.utm_medium,
                "utm_campaign": d.utm_campaign,
                "links_checked": d.links_checked,
                "requires_approval": d.requires_approval,
                "status": d.status,
            } for did, d in self.drafts.items()},
        )

    def _load(self) -> None:
        data = read_json("vikara_email_drafts")
        if data:
            self._counter = len(data)
            for did, d in data.items():
                self.drafts[did] = EmailCampaignDraft(
                    id=did,
                    product_id=d["product_id"],
                    product_name=d["product_name"],
                    campaign_type=d["campaign_type"],
                    segment=d["segment"],
                    subject_line=d["subject_line"],
                    subject_line_b=d.get("subject_line_b"),
                    preview_text=d.get("preview_text"),
                    body_html=d["body_html"],
                    body_text=d.get("body_text", ""),
                    reply_to=d.get("reply_to"),
                    cta=d.get("cta"),
                    utm_source=d.get("utm_source", ""),
                    utm_medium=d.get("utm_medium", "email"),
                    utm_campaign=d.get("utm_campaign"),
                    links_checked=d.get("links_checked", []),
                    requires_approval=d.get("requires_approval", True),
                    status=d.get("status", "draft"),
                )

