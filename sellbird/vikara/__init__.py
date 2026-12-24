"""Vikara Marketing OS — built on Sellbird.

Vikara Marketing OS is an AI-powered marketing operating system that runs
Hermes Agent as the Marketing Director intelligence layer, with Sellbird
providing the cold outreach engine. It supports multiple SaaS products under
one parent company without mixing their data.

Departments mapped to code:
- Cold outreach  -> Sellbird (discover, enrich, verify, write, send, approve)
- Paid ads       -> vikara/paid_ads.py (research, propose, monitor, optimise)
- Permission email -> vikara/brevo_email.py (draft, segment, schedule, approve)
- SEO            -> vikara/seo_intel.py (keywords, opportunities, audits)
- Competitor intel -> vikara/competitor_intel.py (research, monitor, report)
- Growth analytics -> vikara/growth_analytics.py (events, CAC, LTV, churn)
- Reporting      -> vikara/reporting.py (daily, weekly, monthly)
- Product registry -> vikara/product_registry.py (multi-product)
- Approval workflow -> vikara/approval_workflow.py (propose, approve, audit)

All write actions require explicit approval. Hermes proposes; you execute.
"""

__version__ = "0.1.0"
