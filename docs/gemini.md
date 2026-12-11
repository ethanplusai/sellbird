# Using Google Gemini API (`GEMINI_API_KEY`)

Claude Code is the default and needs no change. If you'd rather run Sellbird on Google's Gemini API (for example on a headless server or Docker container without a Claude/Codex CLI login), set `brain.provider: gemini` and provide `GEMINI_API_KEY`.

## Setup

1. Create an API key in [Google AI Studio](https://aistudio.google.com/apikey) and add it to `.env`:

```env
GEMINI_API_KEY=your-key-here
```

2. Pick **gemini** in `sellbird setup`, run `sellbird train <url> --provider gemini --model gemini-3.5-flash-lite`, or add to `sellbird.local.yaml` (or `sellbird.yaml`):

```yaml
brain:
  provider: gemini
  model: gemini-3.5-flash-lite  # default when omitted; any Gemini generateContent model works
```

3. Verify the key and model without sending a prompt:

```bash
sellbird status --check
```

## What to know

- **No fallback between providers.** Sellbird uses only the provider you configure. If Gemini fails, Sellbird logs the error and pauses or skips the cycle; it never falls back to Claude or Codex. A Gemini-only machine (or Docker container) does not need Claude or Codex signed in.
- **Tool-less by design.** Prompts contain untrusted text (prospect replies, scraped pages). Sellbird calls `generateContent` with plain text only — no `tools`, `toolConfig`, code execution, or web-search grounding are ever attached.
- **Key handling.** `GEMINI_API_KEY` (or fallback `GOOGLE_API_KEY`) is sent only in the `x-goog-api-key` HTTP header to `https://generativelanguage.googleapis.com/v1beta` — never in URL query parameters and redacted from any error output.
- **Models and thinking output.** The default model is `gemini-3.5-flash-lite`. You can set `brain.model` to any Gemini model supporting `generateContent` (such as `gemini-flash-latest` or `gemini-pro-latest`). Internal thinking parts (`thought: true`) from thinking models are automatically excluded so downstream JSON and email parsers see only the final response.
- **Usage and budgets.** Because API keys do not have subscription quota windows, `is_within_budget` uses Sellbird's daily call counter for `gemini` calls (`gemini_calls`), completely separate from `claude` and `codex` counts. Input, output, and cached token counts are recorded in `usage_events`.
- **Pause and recovery.** Missing/invalid keys (`401`/`403`) or invalid model names (`404`) pause Gemini until the key or model changes (detected immediately via fingerprint). Rate limits (`429`) retry with exponential backoff and, if still exhausted, pause Gemini for an hour before automatically resuming.
- **No extra dependencies.** Uses `httpx`, which Sellbird already ships, and works on Linux, macOS, Windows, and Docker.
