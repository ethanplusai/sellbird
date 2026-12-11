"""Gemini API brain adapter for Sellbird.

Runs prompts directly against the Google Gemini REST API using ``GEMINI_API_KEY``
(or ``GOOGLE_API_KEY``) from ``.env`` / process environment. Uses ``httpx`` (already
a core dependency) with no extra packages.

Security invariants (matching Sellbird's Claude and Codex isolation):
- No tools, function declarations, code execution, or web-search grounding are
  ever attached to requests: prompts carry untrusted prospect text.
- Requests go strictly to Google's fixed Generative Language API host
  (``https://generativelanguage.googleapis.com/v1beta``).
- The API key travels only in the ``x-goog-api-key`` header (never in URL query
  parameters) and is never included in error messages or logs.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from dataclasses import dataclass, field
from typing import Callable

import httpx
from dotenv import load_dotenv

from sellbird.paths import PROJECT_ROOT

DEFAULT_MODEL = "gemini-3.5-flash-lite"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
_MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class GeminiError(Exception):
    """Typed Gemini API failure matching Brain's provider error handling."""

    def __init__(self, message: str, *, kind: str = "api", retryable: bool = False):
        super().__init__(message)
        self.kind = kind
        self.retryable = retryable


@dataclass
class GeminiResult:
    text: str
    model: str
    duration_ms: int = 0
    usage: dict[str, int] = field(default_factory=dict)


def validate_model_name(model: str) -> str:
    """Validate a Gemini model ID before interpolating it into a request path."""
    name = (model or "").strip() or DEFAULT_MODEL
    if ".." in name or not _MODEL_RE.fullmatch(name):
        raise GeminiError(
            f"'{name}' is not a valid Gemini model ID.",
            kind="setup",
            retryable=False,
        )
    return name


def resolve_api_key() -> str:
    """Return GEMINI_API_KEY (or GOOGLE_API_KEY), loading .env if needed."""
    key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    if key:
        return key
    env_file = PROJECT_ROOT / ".env"
    if env_file.is_file():
        load_dotenv(str(env_file), override=False)
        key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    return key


class GeminiClient:
    """Async REST client for tool-less Gemini ``generateContent`` calls."""

    def __init__(self, model: str = ""):
        self.model = validate_model_name(model)

    def fingerprint(self) -> tuple[str, str]:
        """Changes when the API key or configured model changes."""
        key = resolve_api_key()
        key_hash = hashlib.sha256(key.encode("utf-8")).hexdigest()[:12] if key else ""
        return (self.model, key_hash)

    def _require_key(self) -> str:
        key = resolve_api_key()
        if not key:
            raise GeminiError(
                "GEMINI_API_KEY is not set. Add GEMINI_API_KEY=... to .env and restart.",
                kind="auth",
                retryable=False,
            )
        return key

    async def preflight(self, timeout: float = 15.0) -> dict:
        """Verify API key and model availability without sending a prompt."""
        key = self._require_key()
        url = f"{GEMINI_API_BASE}/models/{self.model}"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(url, headers={"x-goog-api-key": key})
        except httpx.TimeoutException as e:
            raise GeminiError(
                f"Gemini preflight timed out after {timeout:.0f}s.",
                kind="network",
                retryable=True,
            ) from e
        except httpx.HTTPError as e:
            raise GeminiError(
                f"Could not reach Gemini API ({type(e).__name__}).",
                kind="network",
                retryable=True,
            ) from e

        if resp.status_code == 200:
            try:
                return resp.json()
            except ValueError:
                return {}
        self._raise_http_error(resp, key=key)

    async def run(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        timeout: float = 300.0,
        skip_if: Callable[[], str] | None = None,
    ) -> GeminiResult:
        """Send one tool-less text prompt to Gemini and return text + usage."""
        if skip_if is not None:
            reason = skip_if()
            if reason:
                raise GeminiError(reason, kind="paused", retryable=False)

        key = self._require_key()
        url = f"{GEMINI_API_BASE}/models/{self.model}:generateContent"
        # Strictly text-only: no tools, toolConfig, or grounding attached.
        body: dict = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        }
        if expect_json:
            body["generationConfig"] = {"responseMimeType": "application/json"}

        started = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(
                    url,
                    headers={
                        "x-goog-api-key": key,
                        "content-type": "application/json",
                    },
                    json=body,
                )
        except httpx.TimeoutException as e:
            raise GeminiError(
                f"Gemini call timed out after {timeout:.0f}s.",
                kind="network",
                retryable=True,
            ) from e
        except httpx.HTTPError as e:
            raise GeminiError(
                f"Gemini network error ({type(e).__name__}).",
                kind="network",
                retryable=True,
            ) from e

        duration_ms = int((time.monotonic() - started) * 1000)
        if resp.status_code != 200:
            self._raise_http_error(resp, key=key)

        try:
            data = resp.json()
        except ValueError as e:
            raise GeminiError("Gemini returned invalid JSON.", kind="api", retryable=True) from e

        text = self._extract_text(data)
        usage_meta = data.get("usageMetadata") or {}
        usage = {
            "input_tokens": int(usage_meta.get("promptTokenCount") or 0),
            "output_tokens": int(usage_meta.get("candidatesTokenCount") or 0),
            "cache_read_tokens": int(usage_meta.get("cachedContentTokenCount") or 0),
            "cache_creation_tokens": 0,
        }
        return GeminiResult(
            text=text,
            model=data.get("modelVersion") or self.model,
            duration_ms=duration_ms,
            usage=usage,
        )

    @staticmethod
    def _extract_text(data: dict) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            block = (data.get("promptFeedback") or {}).get("blockReason")
            if block:
                raise GeminiError(f"Gemini blocked prompt ({block}).", kind="api", retryable=False)
            return ""
        first = candidates[0] if isinstance(candidates[0], dict) else {}
        parts = ((first.get("content") or {}).get("parts")) or []
        # Gemini 2.5 thinking models emit parts with {"thought": true}; exclude them.
        chunks = [
            p.get("text", "")
            for p in parts
            if isinstance(p, dict) and not p.get("thought") and isinstance(p.get("text"), str)
        ]
        text = "".join(chunks).strip()
        if not text:
            finish = str(first.get("finishReason") or "")
            if finish and finish not in ("STOP", "MAX_TOKENS"):
                raise GeminiError(
                    f"Gemini returned no text (finishReason={finish}).",
                    kind="api",
                    retryable=False,
                )
        return text

    @staticmethod
    def _raise_http_error(resp: httpx.Response, *, key: str = "") -> None:
        detail = ""
        try:
            err = (resp.json() or {}).get("error") or {}
            detail = str(err.get("message") or "").strip()
        except Exception:
            detail = (resp.text or "").strip()[:200]
        if key and key in detail:
            detail = detail.replace(key, "[REDACTED]")
        msg = f"Gemini API HTTP {resp.status_code}" + (f": {detail}" if detail else "")

        if resp.status_code in (401, 403):
            raise GeminiError(msg, kind="auth", retryable=False)
        if resp.status_code == 400 and "api key" in detail.lower():
            raise GeminiError(msg, kind="auth", retryable=False)
        if resp.status_code == 404:
            raise GeminiError(
                f"{msg} (check brain.model in sellbird.local.yaml)",
                kind="setup",
                retryable=False,
            )
        if resp.status_code == 429:
            raise GeminiError(msg, kind="usage_limit", retryable=True)
        if resp.status_code >= 500:
            raise GeminiError(msg, kind="api", retryable=True)
        raise GeminiError(msg, kind="api", retryable=False)


class GeminiQuotaClient:
    """API-key usage is metered per request, not via subscription quota windows.

    Returning None lets Brain.is_within_budget fall back to Sellbird's daily
    call cap cleanly.
    """

    async def get_utilization(self):
        return None
