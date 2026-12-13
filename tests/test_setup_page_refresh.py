"""The Set up page repaints when a setup action runs from Today.

useOtherWarmup() and connectTrulyInbox() call only loadSetupStatus(), which
repaints the Today rail (#today-setup). loadSetupStatus() must also repaint
the Set up page (loadSetup()) while that page is visible, or its
"Warm up your mailbox" step stays stale until a reload."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import sellbird.dashboard as dash


def _setup_status_calls(setup_body) -> list:
    """Run loadSetupStatus() from app.js under node with a stub DOM and API,
    and return the repaints it asked for."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    source = (Path(dash.__file__).parent / "web" / "app.js").read_text(encoding="utf-8")
    match = re.search(r"^async function loadSetupStatus\(.*?^}\n", source, re.S | re.M)
    assert match, "loadSetupStatus"
    stubs = f"""
const calls = [];
const setupBody = {json.dumps(setup_body)};
const document = {{getElementById(id) {{
  if (id === 'setup-body') return setupBody;
  return {{hidden: false, innerHTML: '', textContent: ''}};
}}}};
const api = async () => ({{}});
function setupRailHtml(data) {{ return '<p>rail</p>'; }}
function setupSteps(data) {{ return [{{done: true}}]; }}
function loadSetup() {{ calls.push('loadSetup'); }}
"""
    script = (stubs + match.group(0) +
              "\n(async () => { await loadSetupStatus();"
              " process.stdout.write(JSON.stringify(calls)); })();")
    out = subprocess.run([node, "-e", script], capture_output=True, text=True,
                         check=True, timeout=30)
    return json.loads(out.stdout)


def test_the_setup_page_is_repainted_while_visible():
    assert _setup_status_calls({"offsetParent": {}, "innerHTML": ""}) == ["loadSetup"]


def test_the_setup_page_is_left_alone_when_it_is_not_on_screen():
    assert _setup_status_calls({"offsetParent": None, "innerHTML": ""}) == []
    assert _setup_status_calls(None) == []
