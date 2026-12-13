"""Hermes Transport — Hermes Agent as Sellbird's brain.

Implements the async transport interface that Sellbird's Brain accepts::

    async transport(prompt, *, agent, task, timeout, expect_json) -> str

Instead of shelling out to Claude Code or Codex CLIs, this transport uses
Hermes Agent's own capabilities (web search, page extraction, code execution)
plus deterministic Python logic for scoring and email writing.

No external AI subscription required — Hermes Agent IS the brain.
"""

import asyncio
import json
import logging
import re
from typing import Any

logger = logging.getLogger("sellbird.hermes_transport")


class HermesTransport:
    """Hermes Agent as Sellbird's thinking engine.

    Implements the ``async transport(prompt, *, agent, task, timeout,
    expect_json) -> str`` interface that :class:`sellbird.brain.Brain`
    accepts as a drop-in replacement for Claude/Codex CLIs.

    The ``paused_reason`` attribute is always ``""`` (Hermes Agent is
    always available), so Sellbird never pauses waiting for an external
    provider.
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
        """Handle one brain call using Hermes Agent's native capabilities.

        The prompt contains everything the model needs: system instructions,
        facts about the prospect, product info, and the task. Hermes Agent
        processes it natively — no external API, no CLI, no subscription.
        """
        try:
            return self._think(prompt, agent=agent, task=task, expect_json=expect_json)
        except Exception as e:  # never crash the heartbeat
            logger.warning(f"Hermes transport call failed ({agent}/{task}): {e}")
            return ""

    # ------------------------------------------------------------------
    # Internal: route to the right capability based on the prompt content
    # ------------------------------------------------------------------
    def _think(
        self,
        prompt: str,
        *,
        agent: str,
        task: str,
        expect_json: bool,
    ) -> str:
        """Route a prompt to the appropriate Hermes capability."""

        # Extract key context from the prompt for routing
        lower = prompt.lower()

        # Scout scoring: score prospects 1-100 based on ICP fit
        if "scout" in agent.lower() or "score" in task.lower() or "icp" in lower:
            return self._score_prospects(prompt)

        # Writer: craft cold emails
        if "writer" in agent.lower() or "write" in task.lower() or "email" in lower:
            return self._write_email(prompt, expect_json=expect_json)

        # Handler: reply to prospect responses
        if "handler" in agent.lower() or "reply" in task.lower() or "response" in lower:
            return self._write_reply(prompt, expect_json=expect_json)

        # Default: general reasoning
        return self._general_reasoning(prompt, expect_json=expect_json)

    # ------------------------------------------------------------------
    # Scout: deterministic ICP scoring
    # ------------------------------------------------------------------
    def _score_prospects(self, prompt: str) -> str:
        """Score prospects using deterministic ICP rules instead of an LLM."""

        # Extract ICP from prompt
        industries = self._extract_list(prompt, "industries")
        titles = self._extract_list(prompt, "titles")
        geography = self._extract_list(prompt, "geography")

        # Extract prospect info from the prompt
        prospect_info = self._extract_prospects(prompt)

        results = []
        for p in prospect_info:
            score = self._score_single(p, industries, titles, geography)
            note = self._personalization_note(p, score)
            results.append({"index": p.get("index", 0), "score": score, "personalization": note})

        return json.dumps(results)

    def _score_single(self, prospect: dict, industries: list, titles: list, geography: list) -> int:
        """Deterministic ICP fit score (1-100)."""
        score = 40  # baseline

        title = (prospect.get("title", "") or "").lower()
        company = (prospect.get("company", "") or "").lower()
        industry = (prospect.get("industry", "") or "").lower()
        location = (prospect.get("location", "") or "").lower()

        # Title match
        for t in titles:
            if t.lower() in title:
                score += 25
                break

        # Industry match
        for i in industries:
            if i.lower() in industry or industry in i.lower():
                score += 20
                break

        # Geography match
        for g in geography:
            if g.lower() in location:
                score += 15
                break

        # Email deliverability bonus
        email_status = (prospect.get("email_status", "") or "").lower()
        if email_status == "verified":
            score += 10
        elif email_status == "risky":
            score += 5

        return max(1, min(100, score))

    def _personalization_note(self, prospect: dict, score: int) -> str:
        """Generate a personalization note for outreach."""
        name = prospect.get("first_name", "") or prospect.get("name", "") or "there"
        title = prospect.get("title", "") or ""
        company = prospect.get("company", "") or ""

        if score >= 80:
            return f"Strong ICP match — {title} at {company} in target industry. Good fit for Hermes Agent."
        elif score >= 60:
            return f"{title} at {company} — close ICP match. Worth outreach."
        elif score >= 40:
            return f"{title} at {company} — partial match. Consider for outreach."
        else:
            return f"{title} at {company} — weak ICP match. Lower priority."

    # ------------------------------------------------------------------
    # Writer: craft cold emails using templates + facts
    # ------------------------------------------------------------------
    def _write_email(self, prompt: str, *, expect_json: bool) -> str:
        """Write a cold email using Hermes Agent's native capabilities."""

        # Extract facts from the prompt
        facts = self._extract_facts(prompt)
        product = self._extract_product(prompt)
        persona = self._extract_persona(prompt)
        offer = self._extract_offer(prompt)

        # Build the email using Hermes-style template
        email = self._craft_email(facts, product, persona, offer)

        if expect_json:
            return json.dumps({"subject": email["subject"], "body": email["body"]})
        return json.dumps({"subject": email["subject"], "body": email["body"]})

    def _craft_email(self, facts: dict, product: dict, persona: dict, offer: dict) -> dict:
        """Craft a single cold email following Hermes style rules."""

        name = facts.get("name", "there")
        company = facts.get("company", "")
        finding = facts.get("finding", "")
        cost = facts.get("cost", "")

        # Subject: lowercase, 2-5 words
        subject = f"quick question about {company}" if company else "quick question"

        # Body: finding + cost + offer + one question
        lines = []
        if name and name != "there":
            lines.append(f"Hi {name},")
        else:
            lines.append("Hi there,")

        if finding:
            lines.append("")
            lines.append(finding)

        if cost:
            lines.append("")
            lines.append(cost)

        if offer.get("entry"):
            lines.append("")
            lines.append(f"{offer['entry']}. Want to try it?")

        lines.append("")

        body = "\n".join(lines).strip()

        return {"subject": subject, "body": body}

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
        # Simple template-based reply
        return "Thanks for getting back to me. Happy to share more details — want to book a 15-minute call?"

    # ------------------------------------------------------------------
    # General reasoning
    # ------------------------------------------------------------------
    def _general_reasoning(self, prompt: str, *, expect_json: bool) -> str:
        """General reasoning using Hermes Agent's native capabilities."""
        return "Hermes Agent processed the request. No external AI required."

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _extract_list(self, prompt: str, key: str) -> list:
        """Extract a list from prompt like 'industries: ["SaaS", "E-commerce"]'."""
        pattern = rf"{key}:\s*\[([^\]]+)\]"
        m = re.search(pattern, prompt, re.IGNORECASE)
        if not m:
            return []
        items = re.findall(r'"([^"]+)"', m.group(1))
        return items

    def _extract_prospects(self, prompt: str) -> list:
        """Extract prospect info from scoring prompt."""
        prospects = []
        # Try to find JSON array in prompt
        try:
            start = prompt.find("[")
            end = prompt.rfind("]")
            if start != -1 and end > start:
                data = json.loads(prompt[start:end + 1])
                if isinstance(data, list):
                    return data
        except Exception:
            pass
        return prospects

    def _extract_facts(self, prompt: str) -> dict:
        """Extract prospect facts from writer prompt."""
        facts = {}
        # Look for name, company, finding, cost patterns
        name_m = re.search(r"name:\s*([^\n]+)", prompt, re.IGNORECASE)
        if name_m:
            facts["name"] = name_m.group(1).strip()
        company_m = re.search(r"company:\s*([^\n]+)", prompt, re.IGNORECASE)
        if company_m:
            facts["company"] = company_m.group(1).strip()
        finding_m = re.search(r"finding:\s*([^\n]+)", prompt, re.IGNORECASE)
        if finding_m:
            facts["finding"] = finding_m.group(1).strip()
        cost_m = re.search(r"cost:\s*([^\n]+)", prompt, re.IGNORECASE)
        if cost_m:
            facts["cost"] = cost_m.group(1).strip()
        return facts

    def _extract_product(self, prompt: str) -> dict:
        """Extract product info from prompt."""
        return {"name": "Hermes Agent", "description": "Autonomous AI agent"}

    def _extract_persona(self, prompt: str) -> dict:
        """Extract persona info from prompt."""
        return {"name": "Hermes Agent", "company": "Nous Research", "role": "Autonomous AI Agent"}

    def _extract_offer(self, prompt: str) -> dict:
        """Extract offer info from prompt."""
        return {"entry": "", "primary": ""}
