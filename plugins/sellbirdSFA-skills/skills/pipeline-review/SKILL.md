---
name: pipeline-review
description: Stage-by-stage review of the Sellbird pipeline. Covers conversion between stages, stalled deals, campaign performance and where the funnel leaks, with recommended moves. Use for pipeline reviews, weekly sales reviews, forecasts or "how are campaigns doing?".
---

# Pipeline review

Find the stage where deals die and say why. Leave out a recital of every number.

## Gather (read-only)

- `pipeline` and `stats`: counts per stage, `new → talking → meeting_booked → proposal → won / lost`, and the found-to-meeting funnel.
- `campaigns_list`: sent, replied and meetings for each campaign. Call `show_campaign_report` for the one the user asks about.
- `conversations_list`: the finer Handler stage (`engaged`, `qualifying`, `presenting`, `negotiating`, `closing`) and the date of the last touch.
- `person_get` for any deal you call out by name.

## Analyse

1. **Conversion at each step:** found → verified → sent → replied → meeting → proposal → won. Name the weakest step. Benchmarks for small-business cold email are a 2–5% reply rate and 20–40% of positive replies turning into meetings. Treat them as guides.
2. **Stalled deals:** `talking` with no touch in 7 days, or `proposal` with none in 14. List each with its last touch and the next action.
3. **Campaign contrast:** set the best campaign against the worst on reply rate. Give the likely cause: the signal used, the offer, the ICP slice or deliverability. Read `cold-email-writing`, `signal-playbook` and `offer-strategy` before you judge the copy.
4. **Deliverability check:** if replies fall while sends hold steady, check `email_records` and `inboxes_list` before you blame the copy.

## Output

- **Headline** (1 line): where the pipeline stands and the single biggest leak.
- **Funnel table:** each stage, its count and the conversion to the next.
- **Stalled deals:** up to 5, each with its next action.
- **Three moves**, ranked by impact: what to change, where, and what it should move.

## Stage changes

`proposal` and `won` are the user's calls. Propose a change with its reason. Call `person_set_stage` or `meeting_record` only after the user confirms that person and that stage. Sellbird never moves a person backwards. Don't try to.
