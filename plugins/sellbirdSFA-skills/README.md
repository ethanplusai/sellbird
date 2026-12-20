# sellbird-sfa-skills

Sales force automation skills for Claude Code, built on Sellbird.

## Install

```
/plugin marketplace add mazharulislam181/sellbird
/plugin install sellbird-sfa-skills@sellbird
```

Or, on Claude Code 2.1.275 or later, in one step:

```
/plugin install sellbird-sfa-skills --marketplace mazharulislam181/sellbird
```

The workflow skills read live data through Sellbird's MCP server. Connect it once with `sellbird connect`, in your own terminal. Without it, the playbooks still work as sales knowledge.

## Skills

**Workflows.** These drive Sellbird's MCP tools and only read. Approving, sending and buying stay your clicks in the dashboard.

| Skill | Use it for |
|---|---|
| `daily-brief` | "What needs me?": your decisions first, then risks, activity and the next move |
| `pipeline-review` | Conversion at each stage, stalled deals, campaign contrast and three ranked moves |
| `outbox-review` | Checks each claim in a draft against the live site, then gives a verdict before you approve |
| `account-plan` | A one-page plan for one account: signal, fit, who decides, opening offer and objection |

**Playbooks.** These are generated from `skills/` in this repository. Sellbird's own agents load the same files.

`prospecting-tactics`, `lead-qualification`, `account-navigation`, `signal-playbook`, `cold-email-writing`, `sales-methodology`, `offer-strategy`, `objection-handling`, `linkedin-outreach`, `selling-to-startups`, `brand-mentions`, `posting-to-social` (with the five social playbooks)

Run one directly with `/sellbird-sfa-skills:<skill>`, for example `/sellbird-sfa-skills:daily-brief`. Claude also loads a skill on its own when your request matches it.

## Editing

- **Playbooks:** edit the source in `skills/`, then run `python scripts/build_sfa_plugin.py`. `tests/test_sfa_plugin.py` fails if the plugin falls out of step with `skills/`.
- **Workflow skills:** edit them in place, under `plugins/sellbirdSFA-skills/skills/`.
- **Releases:** bump `version` in `.claude-plugin/plugin.json` so installed copies pick up the change.
