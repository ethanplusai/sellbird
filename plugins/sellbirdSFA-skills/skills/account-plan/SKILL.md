---
name: account-plan
description: A one-page plan for one target account from what Sellbird knows. Covers fit, buying signals, who decides, how to get in and the opening offer. Use before working a priority account, a big-ticket prospect or a company with several contacts.
---

# Account plan

One page that a seller can act on today.

## Gather (read-only)

1. `companies_list`: find the company, then `company_profile` for its signals and fit score, and the reasons behind them.
2. `company_contacts`: the people Sellbird found, with their role and email status (`verified`, `risky`, `guess`, `invalid`).
3. `conversations_list` and `person_get`: any history with this company. A reply from anyone there stops the sequence to everyone there.
4. `company`: what the user sells and their current offer.

Read `lead-qualification`, `account-navigation`, `signal-playbook` and `offer-strategy` before you write.

## The plan

1. **Why them, why now** (2 lines): the strongest confirmed signal and what it costs them.
2. **Fit:** BANT in one line each. Mark each one known, inferred or unknown. Never present a guess as fact.
3. **Who decides:** the contacts by role, with who to approach first and why. Use `account-navigation`: one thread first, a second only on silence. Only `verified` and `risky` addresses can be emailed.
4. **Opening move:** the first line, built from the signal, and the one free, useful offer.
5. **Likely objection** and the answer to it, from `objection-handling`.
6. **Gaps:** what's missing and the cheapest way to learn it. Confirm a free signal, or check the site.
7. **Next step:** one action with a date.

## Rules

- Use only what Sellbird or the company's own site shows. Don't invent revenue, headcount, tools or people.
- Discovery and paid signals cost money. Propose `discover_estimate` first and let the user run it.
- Keep real names and addresses out of anything written to the repository.
