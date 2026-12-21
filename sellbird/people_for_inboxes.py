"""Find the decision maker behind a role address (info@, hola@, pitch@).

Replies show that a company's general inbox rarely reaches the person who
decides: it is read by whoever handles it, or answered "wrong person". For
each company reached only through such an address, this reads the company's
own site for people with the wanted titles, resolves their address with the
usual finder (pattern + verification), and adds those with a deliverable
address as new prospects. It sends nothing, writes no draft and changes no
campaign; preview mode adds nobody.
"""
from __future__ import annotations

import logging

from sellbird.state import FREE_MAIL_DOMAINS

logger = logging.getLogger(__name__)

DELIVERABLE = ("verified", "risky")
# Not replied yet: the ones still worth reaching by name.
OPEN_STATUSES = ("new", "contacted")
# One site read per company; a call covers this many companies at most.
MAX_COMPANIES = 25
SOURCE = "team_page_for_inbox"


async def _role_prospects(state, prospect_ids):
    if prospect_ids:
        found = [await state.get_prospect(pid) for pid in prospect_ids]
        people = [p for p in found if p]
    else:
        people = [p for status in OPEN_STATUSES for p in await state.get_prospects_by_status(status)]
    return [p for p in people if p.is_role_address]


async def find_people_for_inboxes(state, config=None, env=None, *, prospect_ids=None,
                                  titles=None, dry_run=True, scout=None,
                                  max_companies=MAX_COMPANIES, per_company=1,
                                  max_credits=None, max_added=None) -> dict:
    """Look for named people at the companies behind role addresses.

    Returns {"checked", "added", "companies": [{"domain", "company",
    "inboxes", "people": [{"name", "title", "email", "status", "added"}]}]}.
    """
    by_domain: dict[str, list] = {}
    for p in await _role_prospects(state, prospect_ids):
        domain = p.email.partition("@")[2]
        if domain and domain not in FREE_MAIL_DOMAINS:
            by_domain.setdefault(domain, []).append(p)

    if scout is None:
        from sellbird.agents.scout import Scout
        scout = Scout(brain=None, state=state, config=config, env=env)

    # A preview spends no verifier credit: addresses stay guesses until the
    # user picks whom to add, and only then are they verified.
    scout.verify_emails = not dry_run
    report = {"checked": 0, "added": 0, "companies": [], "credits_used": 0}
    from sellbird.integrations import email_finder
    spent_before = email_finder.paid_checks
    for domain, inboxes in list(by_domain.items())[:max_companies]:
        if max_credits and email_finder.paid_checks - spent_before >= max_credits:
            report["stopped"] = "credit_limit"
            break
        if max_added and report["added"] >= max_added:
            report["stopped"] = "target_reached"
            break
        first = inboxes[0]
        try:
            people = await scout._contacts_from_company(
                first.company_id, domain, first.company, first.industry,
                titles=list(titles) if titles else None, inbox_fallback=False, source=SOURCE, enough=max(1, int(per_company)))
        except Exception as e:  # one unreadable site never stops the rest
            logger.info(f"People for inboxes: couldn't read {domain}: {e}")
            people = []
        report["checked"] += 1
        rows = []
        for person in people:
            person.industry = person.industry or first.industry
            added = False
            if not dry_run and person.email_status in DELIVERABLE \
                    and not await state.get_prospect_by_email(person.email):
                await state.add_prospect(person)
                added = True
                report["added"] += 1
            rows.append({"name": person.full_name(), "title": person.title, "email": person.email,
                         "status": person.email_status, "added": added})
        report["companies"].append({"domain": domain, "company": first.company,
                                    "inboxes": [p.email for p in inboxes], "people": rows})
    report["credits_used"] = email_finder.paid_checks - spent_before
    return report
