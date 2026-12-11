"""Ways to reach a business, read from the HTML of its own site.

Pure functions, no network. Phone numbers are normalised to E.164 for the
country searched and told apart as mobile or landline, which matters where the
buyer lives on WhatsApp: a mobile number is a WhatsApp candidate, a landline
is not.
"""

import os
import re
from dataclasses import dataclass, field
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup

from sellbird.phones import PhoneType, normalize_phone

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<![\w])(?:\+?\d{1,3}[\s.-]?)?\(?\d{1,4}\)?(?:[\s.-]?\d{2,4}){2,4}(?![\w])")
_BAD_EMAIL_END = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".css", ".js")
_BAD_EMAIL_HOST = ("sentry.io", "wixpress.com", "example.com", "sentry-next.wixpress.com")
_WIDGET_HINTS = ("joinchat", "wa-chat", "whatsapp-chat", "elfsight", "getbutton.io",
                 "wa.me/", "api.whatsapp.com", "wa-widget", "whatsapp-button")
_IG_SKIP = {"p", "reel", "reels", "explore", "accounts", "stories", "tv", "share"}
_MAX = 3


def default_region() -> str:
    """ISO country the phones belong to: APIFY_COUNTRY_CODE, else Colombia."""
    return (os.environ.get("APIFY_COUNTRY_CODE", "").strip() or "co").upper()


@dataclass
class Channels:
    whatsapp: list[str] = field(default_factory=list)   # E.164 mobiles and wa.me numbers
    landlines: list[str] = field(default_factory=list)  # E.164
    emails: list[str] = field(default_factory=list)
    instagram: str = ""
    widget: bool = False

    def any(self) -> bool:
        return bool(self.whatsapp or self.landlines or self.emails or self.instagram)


def _email(value: str) -> str:
    value = value.strip().strip(".,;:<>()").lower()
    host = value.rsplit("@", 1)[-1]
    if value.endswith(_BAD_EMAIL_END) or host in _BAD_EMAIL_HOST or "@" not in value:
        return ""
    return value


def _wa_digits(href: str) -> str:
    parts = urlsplit(href)
    host = (parts.hostname or "").lower()
    if host in ("wa.me", "www.wa.me"):
        digits = re.sub(r"\D", "", parts.path)
    elif host.endswith("whatsapp.com"):
        m = re.search(r"phone=\+?(\d+)", parts.query)
        digits = m.group(1) if m else ""
    else:
        return ""
    return digits if len(digits) >= 8 else ""


def extract_channels(html: str, region: str | None = None) -> Channels:
    """Everything the page itself publishes for reaching the business."""
    out = Channels()
    if not html:
        return out
    region = region or default_region()
    soup = BeautifulSoup(html, "html.parser")

    def add(lst: list, value: str) -> None:
        if value and value not in lst and len(lst) < _MAX:
            lst.append(value)

    def add_phone(raw: str, from_whatsapp: bool = False) -> None:
        parsed = normalize_phone(raw, region)
        if not parsed.e164:
            return
        if parsed.phone_type is PhoneType.MOBILE or from_whatsapp:
            add(out.whatsapp, parsed.e164)
        elif parsed.phone_type is PhoneType.LANDLINE:
            add(out.landlines, parsed.e164)

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        low = href.lower()
        if low.startswith("mailto:"):
            add(out.emails, _email(unquote(href[7:].split("?")[0])))
        elif low.startswith("tel:"):
            add_phone(unquote(href[4:]))
        elif wa := _wa_digits(href):
            add_phone("+" + wa, from_whatsapp=True)
        elif "instagram.com/" in low and not out.instagram:
            path = [p for p in urlsplit(href).path.split("/") if p]
            if path and path[0].lower() not in _IG_SKIP:
                out.instagram = f"https://www.instagram.com/{path[0]}/"

    text = soup.get_text(" ", strip=True)
    for m in _EMAIL.findall(text):
        add(out.emails, _email(m))
    footer = soup.find("footer")
    if footer:
        for m in _PHONE.findall(footer.get_text(" ", strip=True)):
            add_phone(m.strip())

    out.widget = bool(out.whatsapp) or any(h in html.lower() for h in _WIDGET_HINTS)
    return out


def phones_for(company: dict, observations: list[dict],
               region: str | None = None) -> tuple[str, str, str]:
    """(phone, type, whatsapp) for one company.

    ``phone`` is the number from its listing, in E.164 when it parses, with
    ``type`` MOBILE, LANDLINE or INVALID. ``whatsapp`` is the first mobile
    number: the listing's, else one the site published.
    """
    region = region or default_region()
    raw = (company.get("phone") or "").strip()
    parsed = normalize_phone(raw, region, company.get("location") or "") if raw else None
    phone = (parsed.e164 or raw) if parsed else ""
    ptype = parsed.phone_type.value if parsed else ""
    whatsapp = parsed.e164 if parsed and parsed.phone_type is PhoneType.MOBILE else ""
    if not whatsapp:
        for o in observations:
            if o.get("signal_code") == "WHATSAPP_NUMBER" and (o.get("value_text") or "").strip():
                whatsapp = o["value_text"].strip()
                break
    return phone, ptype, whatsapp
