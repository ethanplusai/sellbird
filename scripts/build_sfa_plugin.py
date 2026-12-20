"""Build the sellbird-sfa-skills Claude Code plugin from skills/*.md.

The playbooks in skills/ stay the one source of truth: Sellbird's own agents
load them, and this script copies them into the plugin as Agent Skills
(plugins/sellbirdSFA-skills/skills/<name>/SKILL.md) with the frontmatter
Claude Code needs. The workflow skills in the plugin (daily-brief,
pipeline-review, outbox-review, account-plan) are written by hand and are
left alone.

    python scripts/build_sfa_plugin.py          # write the generated skills
    python scripts/build_sfa_plugin.py --check  # exit 1 if they are out of date
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "skills"
PLUGIN = ROOT / "plugins" / "sellbirdSFA-skills"
GENERATED_MARK = "<!-- Generated from skills/{src} by scripts/build_sfa_plugin.py. Edit the source, then rebuild. -->"

# skill folder -> (source file, description Claude Code uses to decide when to load it)
PLAYBOOKS: dict[str, tuple[str, str]] = {
    "prospecting-tactics": (
        "prospecting_tactics.md",
        "Find prospects without paid data tools: search queries, reading company sites, trigger "
        "events and referral mining. Use when building a target list or asking where to find buyers.",
    ),
    "lead-qualification": (
        "lead_qualification.md",
        "Qualify and score leads with BANT, ICP fit and MEDDIC, and decide who to disqualify. Use "
        "when ranking prospects, judging fit, or deciding whether a lead is worth a sequence.",
    ),
    "account-navigation": (
        "account_navigation.md",
        "Work several contacts at one company: entry point, multi-threading and who to email first. "
        "Use when an account has more than one possible buyer.",
    ),
    "signal-playbook": (
        "signal_playbook.md",
        "Turn buying signals (hiring, tech stack, rank, funding, missing features on a site) into the "
        "first line of a cold email, and pick which signal wins. Use when personalising outreach.",
    ),
    "cold-email-writing": (
        "email_frameworks.md",
        "Write and critique cold emails and sequences: length, banned AI phrasing, subject lines, the "
        "observation / angle / breakup sequence and reply-rate data. Use for any cold email work.",
    ),
    "sales-methodology": (
        "sales_methodology.md",
        "Sellbird's operating method for running a sales conversation: the ABC loop, conversation "
        "flow, tone and ethics. Use when planning how to move a conversation forward.",
    ),
    "offer-strategy": (
        "offer_strategy.md",
        "Choose the offer for each stage and close: the offer ladder, closing mechanics and timing. "
        "Use when deciding what to ask for next or how to book the meeting.",
    ),
    "objection-handling": (
        "objection_handling.md",
        "Answer sales objections with the LAARC framework across price, timing, authority and need. "
        "Use when a prospect pushes back or a reply needs an answer.",
    ),
    "linkedin-outreach": (
        "linkedin_outreach.md",
        "LinkedIn connection sequences, message templates and safe rate limits. Use when planning or "
        "writing LinkedIn outreach.",
    ),
    "selling-to-startups": (
        "selling_to_startups.md",
        "Write to startup founders: YC and accelerator timing, recent raises and what not to do. Use "
        "only for prospects that are YC-backed, accelerator-backed or recently funded.",
    ),
    "brand-mentions": (
        "brand_mentions.md",
        "Sort brand mentions Sellbird found, draft replies the user posts themselves, and turn buyers "
        "into leads. Use when working through mentions.",
    ),
    "posting-to-social": (
        "posting_to_social.md",
        "Draft social posts from Sellbird's playbooks for approval, and post only the exact approved "
        "text. Use for any LinkedIn, Facebook, Instagram or X post.",
    ),
}

# Social playbooks travel with posting-to-social as reference files.
SOCIAL_REFERENCES = sorted(p.name for p in SOURCE.glob("social_*.md"))


def _skill_md(folder: str, src: str, description: str) -> str:
    body = (SOURCE / src).read_text(encoding="utf-8").rstrip() + "\n"
    extra = ""
    if folder == "posting-to-social" and SOCIAL_REFERENCES:
        listed = "\n".join(f"- [`{name}`](references/{name})" for name in SOCIAL_REFERENCES)
        extra = (
            "\n## Playbooks shipped with this plugin\n\n"
            "Read the one the user switched on before drafting:\n\n" + listed + "\n"
        )
    return (
        "---\n"
        f"name: {folder}\n"
        f"description: {json.dumps(description)}\n"
        "---\n"
        f"{GENERATED_MARK.format(src=src)}\n\n"
        f"{body}{extra}"
    )


def expected_files() -> dict[Path, str]:
    files: dict[Path, str] = {}
    for folder, (src, description) in PLAYBOOKS.items():
        files[PLUGIN / "skills" / folder / "SKILL.md"] = _skill_md(folder, src, description)
    for name in SOCIAL_REFERENCES:
        files[PLUGIN / "skills" / "posting-to-social" / "references" / name] = (
            SOURCE / name
        ).read_text(encoding="utf-8")
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if generated files are stale")
    args = parser.parse_args(argv)

    stale = []
    for path, text in expected_files().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        stale.append(path.relative_to(ROOT))
        if not args.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")

    if args.check and stale:
        print("Out of date, run: python scripts/build_sfa_plugin.py", file=sys.stderr)
        for p in stale:
            print(f"  {p}", file=sys.stderr)
        return 1
    if not args.check:
        print(f"{len(stale)} file(s) written" if stale else "Plugin skills already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
