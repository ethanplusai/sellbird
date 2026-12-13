"""Automatic-message evidence and conservative follow-up holds. No model calls."""
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SUBJECT_PREFIX = re.compile(
    r'^(?:automatic reply|auto:|autoreply|out of office|undeliverable)', re.I)


def automatic_message(meta: dict | None) -> bool:
    meta = meta or {}
    raw = meta.get('headers', {})
    headers = {str(k).lower(): str(v).strip().lower() for k, v in raw.items()} if isinstance(raw, dict) else {}
    return bool(
        ('auto-submitted' in headers and headers['auto-submitted'] != 'no')
        or any(k in headers for k in ('x-autoreply', 'x-autorespond'))
        or headers.get('precedence') in {'auto_reply', 'bulk', 'junk'}
        or SUBJECT_PREFIX.match(str(meta.get('subject') or '').strip()))


def new_message_text(body: str) -> str:
    """Auto-message subtype checks never inspect anything below a quote."""
    lines = []
    for line in (body or '').splitlines():
        if (line.lstrip().startswith('>')
                or re.match(r'^\s*On .+wrote:\s*$', line, re.I)
                or re.match(r'^\s*(?:From:|[-_]{2,}\s*(?:Original|Forwarded) Message)', line, re.I)):
            break
        lines.append(line)
    return '\n'.join(lines).strip()


def automatic_kind(text: str) -> str:
    text = text.lower()
    if re.search(r'\b(?:no longer (?:with|at|works?(?: (?:at|for))?)|(?:has|have) left (?:the )?(?:company|organisation|organization|firm))\b', text):
        return 'left_company'
    # Remove office-hours ranges before checking return cues. A standalone
    # weekday remains a valid return, including before a month-name date.
    weekday = r'(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|mon|tue|wed|thu|fri|sat|sun)'
    return_text = re.sub(r'\b' + weekday + r'\s*(?:through|to|[-–])\s*' + weekday + r'\b',
                         ' ', text)
    away = re.search(r'\b(?:out of (?:the )?office|away|on leave|on vacation|on holiday)\b', text)
    dated_return = re.search(
        r'\b(?:return(?:ing)?|back|until|through)\s+(?:(?:on|by|after)\s+)?'
        rf'(?:{weekday}\b|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}(?:/\d{4})?|'
        r'\d{1,2}(?:st|nd|rd|th)?\s+(?:january|february|march|april|may|june|july|'
        r'august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)|'
        r'january|february|march|april|may|june|july|august|september|'
        r'october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\b', return_text)
    away = away or dated_return
    if not away and re.search(r'\b(?:not (?:being )?monitored|unmonitored)\b', text):
        return 'not_monitored'
    if ('contact our office' in text
            and not away):
        return 'not_monitored'
    return 'out_of_office'


def followup_hold_until(text: str, zone: str = '', now: datetime | None = None) -> str:
    """Day after a recognizable return date, otherwise seven days from now.

    Numeric dates use month/day; ISO dates and English month names are unambiguous.
    Without a year, accept a next-year occurrence only within 183 days. Only dates after return/until/back
    cues count, so a footer or departure date cannot end the hold early.
    """
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    try:
        tz = ZoneInfo(zone) if zone else timezone.utc
    except (ZoneInfoNotFoundError, ValueError):
        tz = timezone.utc
    local = now.astimezone(tz)
    text = ' '.join(text.split())
    # Inspect every cue: a later conversational 'back to you' must not
    # hide an earlier 'until January 15' return date.
    tails = [text[m.end():m.end() + 100]
             for cues in (r'\b(?:return(?:ing)?|back)\b', r'\b(?:until|through)\b')
             for m in re.finditer(cues, text, re.I)]
    tail = ' | '.join(tails)
    # Parse exact formats, never guess a date from arbitrary numbers.
    patterns = (
        (r'\b\d{4}-\d{2}-\d{2}\b', ('%Y-%m-%d',)),
        (r'\b\d{1,2}/\d{1,2}(?:/\d{4})?\b', ('%m/%d/%Y', '%m/%d')),
        (r'\b[A-Za-z]+ \d{1,2}(?:st|nd|rd|th)?(?:,? \d{4})?\b',
         ('%B %d, %Y', '%b %d, %Y', '%B %d %Y', '%b %d %Y', '%B %d', '%b %d')),
        (r'\b\d{1,2}(?:st|nd|rd|th)? [A-Za-z]+(?: \d{4})?\b',
         ('%d %B %Y', '%d %b %Y', '%d %B', '%d %b')),
    )
    for pattern, formats in patterns:
        for match in re.finditer(pattern, tail):
            value = re.sub(r'(\d)(st|nd|rd|th)\b', r'\1', match.group(), flags=re.I)
            for fmt in formats:
                try:
                    # Supply this year before parsing, including leap days.
                    parsed = datetime.strptime(value if '%Y' in fmt else f'{value} {local.year}',
                                               fmt if '%Y' in fmt else fmt + ' %Y')
                    if '%Y' not in fmt and parsed.date() < local.date():
                        parsed = parsed.replace(year=local.year + 1)
                        if (parsed.date() - local.date()).days > 183:
                            continue
                    if parsed.date() < local.date():
                        continue
                    until = parsed.replace(tzinfo=tz) + timedelta(days=1)
                    return until.astimezone(timezone.utc).replace(tzinfo=None).isoformat()
                except ValueError:
                    continue
    weekday = re.search(r'\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b', tail, re.I)
    if weekday:
        day = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'].index(weekday.group().lower())
        delta = (day - local.weekday()) % 7
        until = (local + timedelta(days=delta + 1)).replace(hour=0, minute=0, second=0, microsecond=0)
        return until.astimezone(timezone.utc).replace(tzinfo=None).isoformat()
    return (now.astimezone(timezone.utc) + timedelta(days=7)).replace(tzinfo=None).isoformat()


def followups_held(prospect, now: datetime | None = None) -> bool:
    value = getattr(prospect, 'followup_hold_until', '')
    if not value:
        return False
    try:
        until = datetime.fromisoformat(value)
        if until.tzinfo is None:
            until = until.replace(tzinfo=timezone.utc)
        return until > (now or datetime.now(timezone.utc))
    except (ValueError, TypeError):
        return True  # malformed stored hold must not enable sending
