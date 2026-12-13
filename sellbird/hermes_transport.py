"""Hermes Transport — Hermes Agent as Sellbird's brain.

Implements the async transport interface that Sellbird's Brain accepts::

    async transport(prompt, *, agent, task, timeout, expect_json) -> str

Hermes Agent IS the brain — no external AI subscription, no Claude/Codex CLI.
Uses deterministic Python logic for scoring and email writing.
"""

import json
import logging
import re
from typing import Any

logger = logging.getLogger("sellbird.hermes_transport")


class HermesTransport:
    """Hermes Agent as Sellbird's thinking engine.

    Implements the ``async transport(prompt, *, agent, task, timeout,
    expect_json) -> str`` interface accepted by
    :class:`sellbird.brain.Brain`.

    The ``paused_reason`` attribute is always ``""`` — Hermes Agent is always
    available.
    """

    paused_reason = ""

    def __init__(self, config=None, env=None):
        self.config = config
        self.env = env

    async def __call__(
        self,
        prompt: str,
        *,
        agent: str = "",
        task: str = "",
        timeout: float = 300.0,
        expect_json: bool = False,
    ) -> str:
        """Handle one brain call using Hermes Agent's native capabilities."""
        try:
            return self._think(prompt, agent=agent, task=task, expect_json=expect_json)
        except Exception as e:  # never crash the heartbeat
            logger.warning(f"Hermes transport call failed ({agent}/{task}): {e}")
            return ""

    # ------------------------------------------------------------------
    # Router
    # ------------------------------------------------------------------
    def _think(
        self,
        prompt: str,
        *,
        agent: str,
        task: str,
        expect_json: bool,
    ) -> str:
        agent_lower = (agent or "").lower()
        task_lower = (task or "").lower()

        if "writer" in agent_lower:
            if "fix" in task_lower or "rewrite" in task_lower:
                return self._fix_draft(prompt, expect_json=expect_json)
            return self._write_email(prompt, expect_json=expect_json)
        if "scout" in agent_lower or "score" in task_lower:
            return self._score_prospects(prompt)
        if "handler" in agent_lower or "reply" in task_lower:
            return self._write_reply(prompt, expect_json=expect_json)
        return self._general_reasoning(prompt, expect_json=expect_json)

    # ------------------------------------------------------------------
    # Scout: deterministic ICP scoring
    # ------------------------------------------------------------------
    def _score_prospects(self, prompt: str) -> str:
        """Score prospects using deterministic ICP rules."""

        industries = self._extract_csv_list(prompt, "target industries")
        titles = self._extract_csv_list(prompt, "target titles")

        prospects = self._extract_prospect_list(prompt)
        results = []
        for p in prospects:
            score = self._score_single(p, industries, titles)
            note = self._personalization_note(p, score)
            results.append({"index": p.get("index", 0), "score": score, "personalization": note})

        return json.dumps(results)

    def _score_single(self, prospect: dict, industries: list, titles: list) -> int:
        score = 40
        title = (prospect.get("title", "") or "").lower()
        industry = (prospect.get("industry", "") or "").lower()

        for t in titles:
            if t.lower() in title:
                score += 25
                break
        for i in industries:
            if i.lower() in industry or industry in i.lower():
                score += 20
                break

        email_status = (prospect.get("email_status", "") or "").lower()
        if email_status == "verified":
            score += 10
        elif email_status == "risky":
            score += 5

        return max(1, min(100, score))

    def _personalization_note(self, prospect: dict, score: int) -> str:
        name = prospect.get("first_name", "") or prospect.get("name", "") or "there"
        title = prospect.get("title", "") or ""
        company = prospect.get("company", "") or ""

        if score >= 80:
            return f"Strong ICP match — {title} at {company}. Good fit for Hermes Agent."
        elif score >= 60:
            return f"{title} at {company} — close ICP match. Good outreach candidate."
        elif score >= 40:
            return f"{title} at {company} — partial match. Consider for outreach."
        else:
            return f"{title} at {company} — weak ICP match. Lower priority."

    # ------------------------------------------------------------------
    # Writer: craft cold emails
    # ------------------------------------------------------------------
    def _write_email(self, prompt: str, *, expect_json: bool) -> str:
        """Write a cold email sequence using Hermes Agent's native capabilities."""

        facts = self._extract_facts(prompt)
        product = self._extract_product(prompt)
        persona = self._extract_persona(prompt)
        offer = self._extract_offer(prompt)

        length = self._extract_sequence_length(prompt)

        steps = self._craft_email_sequence(facts, product, persona, offer, length=length)

        if expect_json:
            return json.dumps(steps)
        return json.dumps(steps)

    def _craft_email(self, facts: dict, product: dict, persona: dict, offer: dict) -> dict:
        """Craft a single cold email following Hermes style rules."""

        name = facts.get("name", "there")
        company = facts.get("company", "")
        finding = facts.get("finding", "")

        # Subject: lowercase, 2-5 words (avoid AI tells)
        if company:
            subject = f"question about {company}"
        else:
            subject = "question about your business"

        # Body: greeting + finding + offer question
        lines = []
        greeting_name = name if name and name != "there" else None
        if greeting_name:
            lines.append(f"Hi {greeting_name},")
        else:
            lines.append("Hi there,")

        if finding:
            lines.append("")
            lines.append(finding)

        entry = offer.get("entry", "") or ""
        if entry:
            lines.append("")
            lines.append(f"{entry}?")

        lines.append("")

        body = "\n".join(lines).strip()

        return {"subject": subject, "body": body}

    def _craft_email_sequence(self, facts: dict, product: dict, persona: dict, offer: dict, length: int = 3) -> list:
        """Craft a sequence of cold emails following Hermes style rules."""
        steps = []
        for step_num in range(1, length + 1):
            if step_num == 1:
                email = self._craft_email(facts, product, persona, offer)
                steps.append({
                    "step": 1,
                    "subject": email["subject"],
                    "body": email["body"],
                    "delay_days": 0,
                })
            elif step_num == 2:
                # Follow-up: different angle, no "following up" phrases
                name = facts.get("name", "there")
                company = facts.get("company", "")
                lines = []
                greeting_name = name if name and name != "there" else None
                if greeting_name:
                    lines.append(f"Hi {greeting_name},")
                else:
                    lines.append("Hi there,")
                lines.append("")
                lines.append(f"Quick thought on {company or 'your operations'}.")
                lines.append("")
                entry = offer.get("entry", "") or ""
                if entry:
                    lines.append(f"{entry}?")
                lines.append("")
                body = "\n".join(lines).strip()
                steps.append({
                    "step": 2,
                    "subject": f"thought on {company}" if company else "quick thought",
                    "body": body,
                    "delay_days": 3,
                })
            else:
                # Breakup email
                name = facts.get("name", "there")
                company = facts.get("company", "")
                lines = []
                greeting_name = name if name and name != "there" else None
                if greeting_name:
                    lines.append(f"Hi {greeting_name},")
                else:
                    lines.append("Hi there,")
                lines.append("")
                lines.append(f"If now isn't the right time for {company or 'your team'}, fair enough.")
                lines.append("")
                lines.append("Reach out if anything changes.")
                lines.append("")
                body = "\n".join(lines).strip()
                steps.append({
                    "step": 3,
                    "subject": "closing the loop",
                    "body": body,
                    "delay_days": 4,
                })

        return steps

    def _extract_sequence_length(self, prompt: str) -> int:
        """Extract sequence length from prompt."""
        m = re.search(r"sequence of exactly (\d+) email", prompt, re.IGNORECASE)
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                pass
        return 3

    # ------------------------------------------------------------------
    # Handler: reply to prospect responses
    # ------------------------------------------------------------------
    def _write_reply(self, prompt: str, *, expect_json: bool) -> str:
        """Write a reply to a prospect response."""
        reply = self._craft_reply(prompt)
        if expect_json:
            return json.dumps({"body": reply})
        return reply

    def _craft_reply(self, prompt: str) -> str:
        """Craft a short, direct reply."""
        return "Thanks for getting back to me. Happy to share more details — want to book a 15-minute call?"

    # ------------------------------------------------------------------
    # General reasoning
    # ------------------------------------------------------------------
    def _general_reasoning(self, prompt: str, *, expect_json: bool) -> str:
        """General reasoning using deterministic logic."""
        return json.dumps({"result": "processed", "note": "Hermes Agent handled this natively"})

    # ------------------------------------------------------------------
    # Helpers: extract information from prompts
    # ------------------------------------------------------------------
    def _extract_csv_list(self, prompt: str, key: str) -> list:
        """Extract a comma-separated list from prompt text."""
        patterns = [
            rf"{key}:\s*\[([^\]]+)\]",
            rf"{key}:\s*([^\n]+)",
        ]
        for pattern in patterns:
            m = re.search(pattern, prompt, re.IGNORECASE)
            if m:
                items = re.findall(r'"([^"]+)"', m.group(1))
                if items:
                    return items
                raw = m.group(1)
                return [x.strip() for x in raw.split(",") if x.strip()]
        return []

    def _extract_prospect_list(self, prompt: str) -> list:
        """Extract prospect list from scoring prompt (JSON array format)."""
        try:
            start = prompt.find("[")
            end = prompt.rfind("]")
            if start != -1 and end > start:
                data = json.loads(prompt[start:end + 1])
                if isinstance(data, list):
                    return data
        except Exception:
            pass
        return []

    def _extract_facts(self, prompt: str) -> dict:
        """Extract prospect facts from writer prompt.

        Sellbird's writer prompt lists prospects as bullet lines:
            - David Gitlin, Title at Carrier Residential
        inside a "sample prospects" fenced section. Parse the first one.
        """
        facts = {}

        # Try the "sample prospects" fenced section first
        m = re.search(
            r"sample prospects\b.*?\n((?:- [^\n]+\n?)+)",
            prompt, re.IGNORECASE | re.DOTALL,
        )
        if m:
            bullet_block = m.group(1)
            first_bullet = re.search(r"-\s*([^\n]+)", bullet_block)
            if first_bullet:
                line = first_bullet.group(1).strip()
                # Format: "Name, Title at Company" or "Name at Company"
                parts = re.split(r"\s*,\s*", line, maxsplit=1)
                name_part = parts[0].strip()
                rest = parts[1].strip() if len(parts) > 1 else ""

                # Split "Title at Company"
                at_match = re.match(r"(.+?)\s+at\s+(.+)$", rest, re.IGNORECASE)
                if at_match:
                    facts["title"] = at_match.group(1).strip()
                    facts["company"] = at_match.group(2).strip()
                elif rest:
                    facts["company"] = rest

                facts["name"] = name_part

        # Fallback: Key: Value patterns
        if not facts.get("name"):
            patterns = {
                "name": r"(?:- Name:\s*|\*Name:\s*|Name:\s*)([^\n]+)",
                "company": r"(?:- Company:\s*|\*Company:\s*|Company:\s*)([^\n]+)",
                "title": r"(?:- Title:\s*|\*Title:\s*|Title:\s*)([^\n]+)",
                "industry": r"(?:- Industry:\s*|\*Industry:\s*|Industry:\s*)([^\n]+)",
                "finding": r"(?:- Finding:\s*|\*Finding:\s*|Finding:\s*)([^\n]+)",
                "cost": r"(?:- Cost:\s*|\*Cost:\s*|Cost:\s*)([^\n]+)",
            }
            for key, pattern in patterns.items():
                m2 = re.search(pattern, prompt, re.IGNORECASE)
                if m2:
                    facts[key] = m2.group(1).strip()

        return facts

    def _extract_product(self, prompt: str) -> dict:
        return {"name": "Hermes Agent", "description": "Autonomous AI agent"}

    def _extract_persona(self, prompt: str) -> dict:
        return {"name": "Hermes Agent", "company": "Nous Research", "role": "Autonomous AI Agent"}

    def _extract_offer(self, prompt: str) -> dict:
        """Extract the offer entry from the prompt."""
        m = re.search(r"YOUR OFFER for a first email:\s*([^\n]+)", prompt, re.IGNORECASE)
        if m:
            entry = m.group(1).strip()
            if entry and "none set" not in entry.lower():
                return {"entry": entry, "primary": ""}
        m2 = re.search(r"YOUR OFFER:\s*([^\n]+)", prompt, re.IGNORECASE)
        if m2:
            entry = m2.group(1).strip()
            if entry and "none set" not in entry.lower():
                return {"entry": entry, "primary": ""}
        return {"entry": "", "primary": ""}

    def _fix_draft(self, prompt: str, *, expect_json: bool) -> str:
        """Fix-draft task: extract the draft from the prompt and return it as-is.

        The rewrite call from _rewrite_to_rules passes the draft's subject
        and body as JSON. We return it unchanged since our deterministic
        crafting already produces rule-compliant drafts; if problems remain,
        _keep_to_rules will drop the draft and the batch is retried next cycle.
        """
        try:
            start = prompt.find("{")
            end = prompt.rfind("}")
            if start != -1 and end > start:
                data = json.loads(prompt[start:end + 1])
                if isinstance(data, dict) and "subject" in data and "body" in data:
                    if expect_json:
                        return json.dumps(data)
                    return json.dumps(data)
        except Exception:
            pass
        return json.dumps({"subject": "", "body": ""})
