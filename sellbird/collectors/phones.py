"""Phone numbers a business publishes on its own site, and whose they are.

Small businesses print numbers everywhere: a ``tel:`` link in the header, a
WhatsApp button (``wa.me/9715...``), "Call Dana: +971 50 ..." under a team
card. This reads them all from the pages Scout already fetched (no extra
requests), puts each in E.164 form, says what kind it is, and gives it to a
person when the site prints it next to that person's name.

Kinds, most personal first:

- ``whatsapp``: a WhatsApp link. In much of the world this is a mobile.
- ``mobile``: a mobile number by its country's numbering plan.
- ``phone``: a number whose kind the numbering plan doesn't say (US/Canada).
- ``office``: a landline or toll-free number by the numbering plan.

A number printed on two or more pages is the business's own line (a header,
a footer, a floating WhatsApp button), never one person's, even when a name
happens to sit near it on one page.
"""

from __future__ import annotations

import html as html_lib
import re
from urllib.parse import unquote

from sellbird.consent import normalise_phone

# Country calling codes for numbers printed without one ("050 000 0000"),
# read as the business's own country. Only countries named here: a local
# number from anywhere else is skipped rather than guessed.
CALLING_CODES = {
    "AE": "971", "SA": "966", "QA": "974", "KW": "965", "BH": "973", "OM": "968",
    "US": "1", "CA": "1", "GB": "44", "AU": "61", "NZ": "64", "IE": "353",
    "PK": "92", "IN": "91", "EG": "20", "JO": "962", "LB": "961", "MA": "212",
    "DE": "49", "FR": "33", "NL": "31", "ES": "34", "IT": "39", "ZA": "27",
    "NG": "234", "SG": "65", "MY": "60",
}

# The first digits of a mobile number after the country code. A country
# listed here with a number that doesn't match is a landline ("office").
MOBILE_PREFIXES = {
    "971": ("5",), "966": ("5",), "974": ("3", "5", "6", "7"), "965": ("5", "6", "9"),
    "973": ("3", "6"), "968": ("7", "9"), "44": ("7",), "61": ("4",), "64": ("2",),
    "353": ("8",), "92": ("3",), "91": ("6", "7", "8", "9"), "20": ("1",), "962": ("7",),
    "961": ("3", "7", "8"), "212": ("6", "7"), "49": ("15", "16", "17"), "33": ("6", "7"),
    "31": ("6",), "34": ("6", "7"), "39": ("3",), "27": ("6", "7", "8"),
    "234": ("7", "8", "9"), "65": ("8", "9"), "60": ("1",),
}
_CODES_LONGEST_FIRST = sorted(MOBILE_PREFIXES, key=len, reverse=True)

KIND_RANK = {"whatsapp": 4, "mobile": 3, "phone": 2, "office": 1}

# Words that make a bare local number on the same line a phone number, not
# an order number or a date.
_CUE = re.compile(r"(?i)\b(?:tel|phone|call|mob(?:ile)?|cell|whats ?app|contact|direct|ph|t|m)\b\.?\s*[:\-]?"
                  r"|[\u260e\u260f\U0001f4de\U0001f4f1]|\u0647\u0627\u062a\u0641|\u062c\u0648\u0627\u0644")
_INTL = re.compile(r"(?<![\w+])(?:\+|00)\s?\d{1,3}[\s.\-()]*\d[\d\s.\-()]{5,16}\d(?![\d])")
_LOCAL = re.compile(r"(?<![\d+])0\d[\d\s.\-]{6,12}\d(?![\d])")
_TEL_LINK = re.compile(r"""(?is)<a\b[^>]*\bhref\s*=\s*["']\s*tel:([^"']+)["'][^>]*>""")
_WA_LINK = re.compile(
    r"""(?is)<a\b[^>]*\bhref\s*=\s*["'][^"']*?(?:wa\.me/|whatsapp\.com/send/?\?(?:[^"']*?&(?:amp;)?)?phone=)"""
    r"""(\+?[\d%\s\-]{7,22})[^"']*["'][^>]*>""")
_MARK = re.compile(r"\[\[(TEL|WA):(\+?\d{7,15})\]\]")


def calling_code(country: str) -> str:
    return CALLING_CODES.get((country or "").strip().upper(), "")


def kind_of(number: str) -> str:
    """mobile / office / phone for an E.164 number, by its country's plan."""
    digits = (number or "").lstrip("+")
    for code in _CODES_LONGEST_FIRST:
        if digits.startswith(code):
            rest = digits[len(code):]
            return "mobile" if rest.startswith(MOBILE_PREFIXES[code]) else "office"
    return "phone"


def normalise(raw: str, country: str = "") -> str:
    """E.164 ("+971500000000"), or '' when it isn't a usable number. A
    number with no country code needs the business's country."""
    raw = unquote(html_lib.unescape(str(raw or ""))).strip()
    raw = raw.split("?")[0].split(";")[0]
    digits = re.sub(r"\D", "", raw)
    international = raw.startswith("+") or raw.startswith("00")
    if not international:
        code = calling_code(country)
        # wa.me always carries the country code, with no plus.
        if raw[:1] != "0" and code and digits.startswith(code) and len(digits) > len(code) + 6:
            return normalise_phone("+" + digits)
        if not code:
            return ""
        return normalise_phone(digits, default_country=code)
    return normalise_phone(raw)


def _marked(html: str) -> str:
    """The page with each tel:/WhatsApp link turned into visible text
    ("[[TEL:+97150...]]"), so the link sits on the line where it shows."""
    def tel(m):
        return f"{m.group(0)} [[TEL:{re.sub(r'[^0-9+]', '', unquote(m.group(1)))}]] "

    def wa(m):
        number = re.sub(r"\D", "", unquote(m.group(1)))
        return f"{m.group(0)} [[WA:{number}]] "

    return _WA_LINK.sub(wa, _TEL_LINK.sub(tel, html))


def _fold(text: str) -> str:
    from sellbird.collectors.people import fold_accents
    return re.sub(r"\s+", " ", fold_accents(text or "").lower()).strip()


def numbers_on_page(html: str, url: str = "", country: str = "") -> list[dict]:
    """Every number on one page: {"number", "kind", "line", "evidence", "url"}.

    ``line`` is the visible line's index, for matching numbers to names.
    """
    from sellbird.collectors.people import page_lines

    lines = page_lines(_marked((html or "")[:1_500_000]))
    found: list[dict] = []
    seen: set[tuple[str, int]] = set()

    def add(raw, i, line, whatsapp=False, international_only=False):
        number = normalise(raw, "" if international_only else country)
        if not number or (number, i) in seen:
            return
        seen.add((number, i))
        kind = "whatsapp" if whatsapp else kind_of(number)
        for rec in found:
            if rec["number"] == number and rec["line"] == i:
                if KIND_RANK[kind] > KIND_RANK[rec["kind"]]:
                    rec["kind"] = kind
                return
        found.append({"number": number, "kind": kind, "line": i,
                      "evidence": _MARK.sub("", line).strip()[:160], "url": url})

    for i, line in enumerate(lines):
        for m in _MARK.finditer(line):
            kind, raw = m.groups()
            if kind == "WA":
                # wa.me numbers always carry their country code.
                add("+" + raw.lstrip("+"), i, line, whatsapp=True)
            else:
                add(raw, i, line)
        plain = _MARK.sub(" ", line)
        for m in _INTL.finditer(plain):
            add(m.group(0), i, line, international_only=True)
        if _CUE.search(plain):
            for m in _LOCAL.finditer(plain):
                add(m.group(0), i, line)
    # A WhatsApp link and the same number as text are one number.
    best: dict[tuple[str, int], dict] = {}
    for rec in found:
        key = (rec["number"], rec["line"])
        if key not in best or KIND_RANK[rec["kind"]] > KIND_RANK[best[key]["kind"]]:
            best[key] = rec
    return list(best.values())


def _person_key(p: dict) -> tuple[str, str]:
    return (p.get("first_name", "").lower(), p.get("last_name", "").lower())


# How far above a number a name may sit and still own it (a card: name,
# title, then phone), and how far below (phone printed before the name).
LINES_ABOVE = 4
LINES_BELOW = 1


def _owner_line(lines: list[str], i: int, people: list[dict]) -> tuple[str, str] | None:
    """The person whose name is nearest above (or just below) line i."""
    needles = []
    firsts = [_fold(p.get("first_name", "")) for p in people]
    for p in people:
        full = _fold(p.get("full_name") or f"{p.get('first_name', '')} {p.get('last_name', '')}")
        first = _fold(p.get("first_name", ""))
        options = [full] if full else []
        # A first name alone ("Call Dana on ...") only when no one else shares it.
        if first and len(first) > 2 and firsts.count(first) == 1:
            options.append(first)
        needles.append((p, [o for o in options if o]))

    def at(j):
        text = _fold(lines[j])
        hits = [p for p, opts in needles if any(re.search(rf"\b{re.escape(o)}\b", text) for o in opts)]
        return hits

    order = [i] + [i - d for d in range(1, LINES_ABOVE + 1)] + [i + d for d in range(1, LINES_BELOW + 1)]
    for j in order:
        if 0 <= j < len(lines):
            hits = at(j)
            if len(hits) == 1:
                return _person_key(hits[0])
            if len(hits) > 1:
                return None     # two people on one line: can't tell whose
    return None


def find_phones(pages: list[tuple[str, str]], people: list[dict], country: str = "") -> dict:
    """Numbers across a site's pages.

    Returns {"company": [records], "people": {(first, last): record}}. Each
    record is {"number", "kind", "person" ("" or a full name), "evidence",
    "url"}. Company numbers come best first: an office line, then the rest.
    A person's record is their most personal number (WhatsApp, then mobile).
    """
    from sellbird.collectors.people import page_lines

    per_page: list[tuple[str, list[str], list[dict]]] = []
    pages_with: dict[str, set[str]] = {}
    for url, html in pages:
        recs = numbers_on_page(html, url, country)
        per_page.append((url, page_lines(_marked((html or "")[:1_500_000])), recs))
        for r in recs:
            pages_with.setdefault(r["number"], set()).add(url)

    names = {_person_key(p): (p.get("full_name") or f"{p.get('first_name', '')} {p.get('last_name', '')}").strip()
             for p in people}
    personal: dict[tuple[str, str], dict] = {}
    claimed: dict[str, set] = {}
    shared: dict[str, dict] = {}
    for url, lines, recs in per_page:
        for r in recs:
            site_wide = len(pages_with[r["number"]]) > 1
            owner = None if site_wide or not people else _owner_line(lines, r["line"], people)
            if owner:
                claimed.setdefault(r["number"], set()).add(owner)
                rec = dict(r, person=names.get(owner, ""))
                cur = personal.get(owner)
                if cur is None or KIND_RANK[rec["kind"]] > KIND_RANK[cur["kind"]]:
                    personal[owner] = rec
            else:
                cur = shared.get(r["number"])
                if cur is None or KIND_RANK[r["kind"]] > KIND_RANK[cur["kind"]]:
                    shared[r["number"]] = dict(r, person="")
    # A number two people both claim is a shared line, not either one's.
    for number, owners in claimed.items():
        if len(owners) > 1:
            for owner in owners:
                if personal.get(owner, {}).get("number") == number:
                    rec = personal.pop(owner)
                    shared.setdefault(number, dict(rec, person=""))
    for rec in list(personal.values()):
        shared.pop(rec["number"], None)

    def company_order(r):
        return (0 if r["kind"] == "office" else 1 if r["kind"] == "phone" else 2,
                -len(pages_with.get(r["number"], ())))

    company = sorted(shared.values(), key=company_order)
    for r in company + list(personal.values()):
        r.pop("line", None)
    return {"company": company, "people": personal}
