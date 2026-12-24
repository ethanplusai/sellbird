"""Vikara Marketing OS — Permission-Based Email Marketing.

Drafts, segments, and prepares email campaigns for Brevo. Sending requires
explicit approval. Central Vikara marketing identity with product-specific
Reply-To addresses.

Never treats email opens as reliable proof of engagement (privacy features
distort open tracking). Respects consent, suppression, and unsubscribe rules.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class EmailProfile:
    product_id: str
    product_name: str
    reply_to: Optional[str] = None
    consent_status: str = "unknown"   # opted_in / opted_out / unknown
    suppression_count: int = 0


@dataclass
class EmailCampaignDraft:
    product_id: str
    product_name: str
    campaign_type: str                 # announcement / promotion / onboarding / retention / education
    segment: str
    subject_line: str
    preview_text: Optional[str]
    body_draft: str
    reply_to: Optional[str]
    cta: Optional[str]
    requires_approval: bool = True
    status: str = "draft"              # draft / approved / sent / rejected / failed


class BrevoEmailPlanner:
    """Prepares permission-based email campaigns. Never sends without
    explicit approval. Uses Brevo via Activepieces/native integration
    (not configured yet — intelligence-only until connected)."""

    CENTRAL_SENDER_NAME = "Vikara Marketing"
    CENTRAL_SENDER_ADDRESS = "campaigns@vikara.com"  # pending domain purchase + auth

    def __init__(self):
        self.profiles: dict[str, EmailProfile] = {}
        self.drafts: dict[str, EmailCampaignDraft] = {}
        self._counter = 0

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

    def draft_campaign(
        self, product_id: str, product_name: str, campaign_type: str,
        segment: str, subject_line: str, body_draft: str,
        reply_to: Optional[str] = None, cta: Optional[str] = None,
        preview_text: Optional[str] = None,
    ) -> EmailCampaignDraft:
        """Draft a campaign. Status is draft until approved."""
        self._counter += 1
        draft = EmailCampaignDraft(
            product_id=product_id,
            product_name=product_name,
            campaign_type=campaign_type,
            segment=segment,
            subject_line=subject_line,
            preview_text=preview_text,
            body_draft=body_draft,
            reply_to=reply_to,
            cta=cta,
        )
        self.drafts[f"email-{self._counter:06d}"] = draft
        return draft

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
        d.status = "approved"
        return d

    def reject_draft(self, draft_id: str, reason: str = "") -> EmailCampaignDraft:
        d = self.drafts.get(draft_id)
        if not d:
            raise KeyError(f"Draft {draft_id} not found")
        d.status = "rejected"
        return d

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
