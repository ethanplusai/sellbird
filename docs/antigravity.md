# Using the Antigravity CLI (`agy`)

Sellbird can run on your Google Antigravity plan through the `agy` CLI instead of Claude or Codex. Calls run in headless print mode (`agy --print --output-format json --disable-slash-commands --sandbox`) from an empty temporary directory with the prompt sent on stdin.

## Prerequisites

- The Antigravity CLI (`agy`) installed and on `PATH`.
- Signed in once by running `agy` in a terminal.
- An available model from `agy models` (for example, `gemini-helium-medium`).

## Configuration

Add a `brain:` block to `sellbird.yaml` (or `sellbird.local.yaml`):

```yaml
brain:
  provider: "agy"
  model: "gemini-helium-medium"
  reasoning_effort: ""  # optional: low | medium | high
```

Check that Sellbird can find `agy` and verify its headless flags without sending a prompt:

```bash
sellbird status --check
```

Usage counts are stored separately in `usage_log.agy_calls` and `usage_events` with `provider = 'agy'`. Because `agy` does not expose a local quota API endpoint, `is_within_budget()` falls back to Sellbird's daily call counter.

## Connecting Sellbird as an MCP server

```bash
sellbird connect agy
```

Or run `sellbird connect` to register Sellbird with every detected agent on the machine. This updates `~/.gemini/config/mcp_config.json` directly using the same atomic write, backup, and re-read verification used for Claude desktop, leaving other MCP entries untouched.

To disconnect:

```bash
sellbird connect agy --remove
```

## Notes

- Sellbird never falls back between providers. If `agy` is paused or not signed in, replies and queued emails wait until you fix it.
- Passing `agy` directly is supported in `sellbird train --provider agy`, `sellbird connect agy`, and `sellbird mcp install|uninstall agy`.
