---
name: vikara-marketingskills-integration
description: Loads coreyhaines31/marketingskills frameworks as Hermes Marketing Director references for paid ads, SEO, copywriting, CRO, and other marketing departments.
version: 0.1.0
---
# Vikara Marketing OS - Marketing Skills Integration

This skill loads the coreyhaines31/marketingskills library as reference frameworks for the Hermes Marketing Director. The marketingskills provide detailed playbooks, decision trees, and output specs for each marketing department.

## Location

The marketingskills library is vendored at sellbird/vikara/skills/marketingskills/.

## Skill-to-Department Mapping

| marketingskills skill | Vikara department | Module |
|---|---|---|
| ads | Paid Advertising | sellbird/vikara/paid_ads.py |
| seo-audit | SEO | sellbird/vikara/seo_intel.py |
| copywriting | Email / Creative | sellbird/vikara/brevo_email.py |
| cro | Website Conversion | sellbird/vikara/seo_intel.py (audit), sellbird/vikara/brevo_email.py (CTA/copy) |
| ab-testing | Website Experiments | sellbird/vikara/reporting.py |
| competitor-profiling | Competitor Intel | sellbird/vikara/competitor_intel.py |
| analytics | Growth Analytics | sellbird/vikara/growth_analytics.py |
| attribution | Revenue/Attribution | sellbird/vikara/growth_analytics.py |
| cold-email | Cold Outreach | Sellbird core |
| emails | Permission Email | sellbird/vikara/brevo_email.py |
| attribution | Revenue Attribution | sellbird/vikara/growth_analytics.py |

## How Hermes Uses These

Before performing any department task, Hermes loads the corresponding marketingskills skill and its references:

1. Read the skill SKILL.md - understand the framework, diagnosis steps, and output format
2. Check product marketing context - read the product registry for the target product (positioning, audience, conversion goal)
3. Load the relevant reference - e.g., for Meta ads decisions, load meta-decision-system.md; for Google Search, load google-search-playbook.md
4. Apply the framework - run the audit, proposal, or analysis using the skill's methodology
5. Output in the skill's format - e.g., SEO audit reports use the executive summary -> findings -> prioritized action plan structure

## Platform Connections (Partial Autonomy)

The marketingskills tools registry (sellbird/vikara/skills/marketingskills/tools/REGISTRY.md) lists MCP/CLI/SDK integrations for each platform:

| Platform | Integration | Read | Write |
|---|---|---|---|
| Google Ads | tools/integrations/google-ads.md | yes | yes |
| Meta Ads | tools/integrations/meta-ads.md | yes | yes |
| TikTok Ads | tools/integrations/tiktok-ads.md | yes | no |
| Brevo | tools/integrations/brevo.md | yes | yes |
| GA4 | tools/integrations/ga4.md | yes | no |
| Google Search Console | tools/integrations/google-search-console.md | yes | no |

For partial autonomy: Hermes connects read-only to pull performance data. Write access (launch campaigns, send emails) requires explicit approval per proposal.

## Rules

- Never estimate missing data - label unavailable inputs as MISSING
- Verify before reporting - an approval is not proof of execution; a workflow call is not proof of success
- Separate facts from assumptions - clearly label verified data vs. hypotheses
- Product data isolation - every record carries product_id; never mix data between Promptforger, Citable, MorphFolio, and AI Slop Checker
- Approval gates - ad spend, email sends, and outbound communications require explicit approval
