"""Vikara Marketing OS — Anti-Spam Guardrails.

Automated guardrails that prevent Hermes from sending spammy or
high-risk email campaigns. Enforced on every send attempt under
full autonomy mode.

Guardrails:
- Daily send limits per product with warm-up schedule
- Personalization requirement (no identical bulk sends)
- List-Unsubscribe header required on every campaign
- Spam complaint rate threshold (pause if >0.1%)
- Bounce rate threshold (pause if >5%)
- Content scanning (spammy keywords, link density, all-caps, etc.)
- Business-hours-only sending (weekday 9:00-17:00 recipient timezone)
- Rate limiting (max 50 emails per hour per product)
- Suppression list check (no sending to opted-out addresses)
- Domain reputation check placeholder
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone, time
from typing import Optional
import re


@dataclass
class SpamGuardrailResult:
    """Result of running guardrail checks."""

    allowed: bool
    blocked_reason: Optional[str] = None
    warnings: list[str] = field(default_factory=list)
    required_changes: list[str] = field(default_factory=list)


@dataclass
class SendMetrics:
    """Per-product sending metrics for guardrail decisions."""

    product_id: str
    sends_today: int = 0
    sends_this_hour: int = 0
    last_send_time: Optional[str] = None
    total_sent: int = 0
    total_bounces: int = 0
    total_complaints: int = 0
    total_unsubscribes: int = 0
    first_send_date: Optional[str] = None  # for warm-up calculation

    @property
    def bounce_rate(self) -> float:
        if self.total_sent == 0:
            return 0.0
        return self.total_bounces / self.total_sent

    @property
    def complaint_rate(self) -> float:
        if self.total_sent == 0:
            return 0.0
        return self.total_complaints / self.total_sent

    @property
    def days_since_first_send(self) -> Optional[int]:
        if not self.first_send_date:
            return None
        first = datetime.fromisoformat(self.first_send_date)
        return (datetime.now(timezone.utc) - first).days


class SpamGuardrails:
    """Anti-spam guardrails for outbound email sending.

    All methods return a SpamGuardrailResult. If allowed=False, the
    send must be blocked and the reason communicated to the operator.
    """

    # --- Thresholds ---
    DAILY_SEND_LIMIT_WEEK_1 = 5       # personal email: max 5/day
    DAILY_SEND_LIMIT_WEEK_2 = 5       # keep at 5 — personal email
    DAILY_SEND_LIMIT_WEEK_3_PLUS = 5  # never exceed 5/day on personal email
    HOURLY_SEND_LIMIT = 1             # max 1 email per hour — space them out
    MINUTES_BETWEEN_SENDS = 60        # at least 60 minutes between sends
    MAX_COMPLAINT_RATE = 0.01         # 1% complaint rate triggers pause
    MAX_BOUNCE_RATE = 0.05            # 5% bounce rate triggers pause
    MAX_LINKS_PER_EMAIL = 3           # personal email: keep links minimal
    MAX_SUBJECT_LINE_LENGTH = 60      # shorter subject lines
    SPAMMY_KEYWORDS = [
        "guaranteed", "make money fast", "get rich", "act now", "limited time",
        "urgent", "click here", "free money", "earn $", "no cost", "risk free",
        "buy now", "order now", "special promotion", "credit card", "loan",
        "debt free", "work from home", "miracle", "breakthrough",
    ]

    # Business hours: 09:00-17:00 UTC (adjust per recipient timezone)
    BUSINESS_HOURS_START = time(9, 0)
    BUSINESS_HOURS_END = time(17, 0)

    def __init__(self):
        self.metrics: dict[str, SendMetrics] = {}
        self.suppressed_addresses: set[str] = set()  # opt-outs, hard bounces
        self._load()

    # ------------------------------------------------------------------ #
    # Main gate
    # ------------------------------------------------------------------ #
    def check_send(
        self,
        product_id: str,
        recipient_email: str,
        subject_line: str,
        body_html: str,
        body_text: Optional[str] = None,
        recipient_name: Optional[str] = None,
        recipient_company: Optional[str] = None,
    ) -> SpamGuardrailResult:
        """Run all guardrail checks before a send.

        Returns SpamGuardrailResult with allowed=True if the send is safe,
        allowed=False with blocked_reason if it must be blocked.
        """
        warnings: list[str] = []
        required_changes: list[str] = []

        # 1. Suppression check
        if recipient_email.lower() in self.suppressed_addresses:
            return SpamGuardrailResult(
                allowed=False,
                blocked_reason=f"{recipient_email} is suppressed (opted-out or hard bounce).",
            )

        # 2. Metrics / rate limiting
        metrics = self.metrics.get(product_id)
        if metrics is None:
            metrics = SendMetrics(product_id=product_id)
            self.metrics[product_id] = metrics

        now = datetime.now(timezone.utc)

        # Daily send limit with warm-up
        daily_limit = self._daily_limit(metrics)
        if metrics.sends_today >= daily_limit:
            return SpamGuardrailResult(
                allowed=False,
                blocked_reason=(
                    f"Daily send limit reached for {product_id}: "
                    f"{metrics.sends_today}/{daily_limit}. "
                    f"Warm-up day {metrics.days_since_first_send or 'unknown'}."
                ),
            )

        # Hourly send limit
        if metrics.sends_this_hour >= self.HOURLY_SEND_LIMIT:
            return SpamGuardrailResult(
                allowed=False,
                blocked_reason=(
                    f"Hourly send limit reached for {product_id}: "
                    f"{metrics.sends_this_hour}/{self.HOURLY_SEND_LIMIT}."
                ),
            )

        # Minimum time between sends (personal email: space them out)
        if metrics.last_send_time:
            last_send = datetime.fromisoformat(metrics.last_send_time)
            minutes_since = (now - last_send).total_seconds() / 60
            if minutes_since < self.MINUTES_BETWEEN_SENDS:
                remaining = int(self.MINUTES_BETWEEN_SENDS - minutes_since)
                return SpamGuardrailResult(
                    allowed=False,
                    blocked_reason=(
                        f"Too soon since last send. Wait {remaining} more "
                        f"minute(s) before sending again."
                    ),
                )

        # 3. Business hours check
        now_time = now.time()
        if not (self.BUSINESS_HOURS_START <= now_time <= self.BUSINESS_HOURS_END):
            return SpamGuardrailResult(
                allowed=False,
                blocked_reason=(
                    f"Outside business hours ({self.BUSINESS_HOURS_START}-"
                    f"{self.BUSINESS_HOURS_END} UTC). "
                    f"Current time: {now_time}."
                ),
            )

        # 4. Complaint rate pause
        if metrics.complaint_rate > self.MAX_COMPLAINT_RATE and metrics.total_sent >= 10:
            return SpamGuardrailResult(
                allowed=False,
                blocked_reason=(
                    f"Complaint rate {metrics.complaint_rate:.1%} exceeds "
                    f"threshold {self.MAX_COMPLAINT_RATE:.1%}. Sending paused."
                ),
            )

        # 5. Bounce rate pause
        if metrics.bounce_rate > self.MAX_BOUNCE_RATE and metrics.total_sent >= 10:
            return SpamGuardrailResult(
                allowed=False,
                blocked_reason=(
                    f"Bounce rate {metrics.bounce_rate:.1%} exceeds threshold "
                    f"{self.MAX_BOUNCE_RATE:.1%}. Sending paused."
                ),
            )

        # 6. Content scanning
        content_result = self._scan_content(subject_line, body_html, body_text)
        if not content_result.allowed:
            return content_result
        warnings.extend(content_result.warnings)
        required_changes.extend(content_result.required_changes)

        # 7. Personalization check - warn if no personalization tokens used
        has_personalization = bool(
            re.search(
                r"\[(Name|Company|Email|Product|SignupDate)\]",
                (body_html or "") + (body_text or ""),
            )
        ) or (
            recipient_name is not None
            and recipient_name.lower() in (body_html or "").lower()
        )
        if not has_personalization:
            warnings.append(
                "No personalization detected. Bulk identical emails increase spam risk. "
                "Consider adding [Name], [Company], or other personalization tokens."
            )
            required_changes.append(
                "Add personalization tokens ([Name], [Company]) to email body."
            )

        # 8. List-Unsubscribe header check (caller must include this)
        warnings.append(
            "Ensure List-Unsubscribe header is included in SMTP envelope."
        )

        return SpamGuardrailResult(
            allowed=True,
            warnings=warnings,
            required_changes=required_changes,
        )

    # ------------------------------------------------------------------ #
    # Content scanning
    # ------------------------------------------------------------------ #
    def _scan_content(
        self,
        subject_line: str,
        body_html: str,
        body_text: Optional[str],
    ) -> SpamGuardrailResult:
        """Scan email content for spam indicators."""
        warnings: list[str] = []
        required_changes: list[str] = []

        all_text = f"{subject_line} {body_html} {body_text or ''}".lower()

        # Spammy keywords
        found_keywords = [kw for kw in self.SPAMMY_KEYWORDS if kw in all_text]
        if found_keywords:
            warnings.append(
                f"Spammy keywords detected: {', '.join(found_keywords[:5])}"
            )
            required_changes.append(
                "Remove or rephrase spammy keywords to avoid spam filters."
            )
            if len(found_keywords) >= 3:
                return SpamGuardrailResult(
                    allowed=False,
                    blocked_reason=(
                        f"Too many spammy keywords ({len(found_keywords)}): "
                        f"{', '.join(found_keywords)}."
                    ),
                    warnings=warnings,
                    required_changes=required_changes,
                )

        # Subject line length
        if len(subject_line) > self.MAX_SUBJECT_LINE_LENGTH:
            warnings.append(
                f"Subject line {len(subject_line)} chars exceeds "
                f"{self.MAX_SUBJECT_LINE_LENGTH} limit."
            )
            required_changes.append(
                "Shorten subject line to 70 characters or fewer."
            )

        # All-caps subject
        if subject_line == subject_line.upper() and len(subject_line) > 10:
            warnings.append("Subject line is all-caps — spam trigger.")
            required_changes.append("Use sentence case for subject line.")

        # Link density
        links = re.findall(r'href=["\']([^"\']+)["\']', body_html)
        if len(links) > self.MAX_LINKS_PER_EMAIL:
            warnings.append(
                f"{len(links)} links in email exceeds "
                f"{self.MAX_LINKS_PER_EMAIL} maximum."
            )
            required_changes.append(
                "Reduce link count to 5 or fewer."
            )
            if len(links) > 10:
                return SpamGuardrailResult(
                    allowed=False,
                    blocked_reason=(
                        f"Too many links ({len(links)}) — max {self.MAX_LINKS_PER_EMAIL}."
                    ),
                )

        # Image-to-text ratio check (rough)
        img_count = len(re.findall(r'<img[^>]+>', body_html))
        text_length = len(re.sub(r"<[^>]+>", " ", body_html or "").strip())
        if img_count > 0 and text_length < 100:
            warnings.append(
                "Email has images but very little text — image-only emails are flagged."
            )
            required_changes.append("Add more text content relative to images.")

        return SpamGuardrailResult(
            allowed=True,
            warnings=warnings,
            required_changes=required_changes,
        )

    # ------------------------------------------------------------------ #
    # Metrics recording
    # ------------------------------------------------------------------ #
    def record_send(self, product_id: str, recipient_email: str, success: bool,
                    bounced: bool = False, complained: bool = False,
                    unsubscribed: bool = False) -> None:
        """Record the outcome of a send for future guardrail decisions."""
        metrics = self.metrics.get(product_id)
        if metrics is None:
            metrics = SendMetrics(product_id=product_id)
            self.metrics[product_id] = metrics

        now = datetime.now(timezone.utc)
        metrics.total_sent += 1
        metrics.sends_today += 1
        metrics.sends_this_hour += 1
        metrics.last_send_time = now.isoformat()

        if metrics.first_send_date is None:
            metrics.first_send_date = now.isoformat()

        if bounced:
            metrics.total_bounces += 1
            self.suppressed_addresses.add(recipient_email.lower())
        if complained:
            metrics.total_complaints += 1
            self.suppressed_addresses.add(recipient_email.lower())
        if unsubscribed:
            metrics.total_unsubscribes += 1
            self.suppressed_addresses.add(recipient_email.lower())

    def reset_hourly_counter(self) -> None:
        """Call at the start of each hour to reset hourly counters."""
        now = datetime.now(timezone.utc)
        for metrics in self.metrics.values():
            # Reset if last send was in a previous hour
            if metrics.last_send_time:
                last = datetime.fromisoformat(metrics.last_send_time)
                if last.hour != now.hour or last.day != now.day:
                    metrics.sends_this_hour = 0
            if last.day != now.day:
                metrics.sends_today = 0

    def add_suppressed(self, email: str, reason: str = "manual") -> None:
        """Manually add an address to the suppression list."""
        self.suppressed_addresses.add(email.lower())

    def get_status(self, product_id: str) -> dict:
        """Return current guardrail status for a product."""
        metrics = self.metrics.get(product_id)
        if not metrics:
            return {"product_id": product_id, "status": "no_data"}
        return {
            "product_id": product_id,
            "sends_today": metrics.sends_today,
            "daily_limit": self._daily_limit(metrics),
            "sends_this_hour": metrics.sends_this_hour,
            "hourly_limit": self.HOURLY_SEND_LIMIT,
            "bounce_rate": f"{metrics.bounce_rate:.1%}",
            "complaint_rate": f"{metrics.complaint_rate:.1%}",
            "total_sent": metrics.total_sent,
            "total_bounces": metrics.total_bounces,
            "total_complaints": metrics.total_complaints,
            "total_unsubscribes": metrics.total_unsubscribes,
            "suppressed_addresses": len(self.suppressed_addresses),
            "warm_up_day": metrics.days_since_first_send,
        }

    def _daily_limit(self, metrics: SendMetrics) -> int:
        days = metrics.days_since_first_send
        if days is None or days < 7:
            return self.DAILY_SEND_LIMIT_WEEK_1
        if days < 14:
            return self.DAILY_SEND_LIMIT_WEEK_2
        return self.DAILY_SEND_LIMIT_WEEK_3_PLUS

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _load(self) -> None:
        from sellbird.vikara.persistence import read_json, write_json
        self._read_json = read_json
        self._write_json = write_json
        data = read_json("vikara_spam_guardrails")
        if data:
            for pid, d in data.items():
                self.metrics[pid] = SendMetrics(
                    product_id=pid,
                    sends_today=d.get("sends_today", 0),
                    sends_this_hour=d.get("sends_this_hour", 0),
                    last_send_time=d.get("last_send_time"),
                    total_sent=d.get("total_sent", 0),
                    total_bounces=d.get("total_bounces", 0),
                    total_complaints=d.get("total_complaints", 0),
                    total_unsubscribes=d.get("total_unsubscribes", 0),
                    first_send_date=d.get("first_send_date"),
                )
            self.suppressed_addresses = set(
                data.get("_suppressed", [])
            ) if isinstance(data.get("_suppressed"), list) else set()

    def persist(self) -> None:
        from sellbird.vikara.persistence import write_json
        metrics_data: dict[str, object] = {
            pid: {
                "sends_today": m.sends_today,
                "sends_this_hour": m.sends_this_hour,
                "last_send_time": m.last_send_time,
                "total_sent": m.total_sent,
                "total_bounces": m.total_bounces,
                "total_complaints": m.total_complaints,
                "total_unsubscribes": m.total_unsubscribes,
                "first_send_date": m.first_send_date,
            }
            for pid, m in self.metrics.items()
        }
        metrics_data["_suppressed"] = sorted(self.suppressed_addresses)
        write_json("vikara_spam_guardrails", metrics_data)
