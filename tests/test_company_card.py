"""The company page's facts card (companyInfoCard in app.js)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

APP_JS = Path(__file__).resolve().parent.parent / "sellbird" / "web" / "app.js"


def _card(company):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    source = APP_JS.read_text(encoding="utf-8")
    card = re.search(r"^function companyInfoCard\(.*?^}\n", source, re.S | re.M).group(0)
    script = ("const escHtml = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;');\n"
              "const safeHref = u => u || '';\n" + card +
              f"\nprocess.stdout.write(companyInfoCard({json.dumps(company)}, null));")
    return subprocess.run([node, "-e", script], capture_output=True, text=True,
                          encoding="utf-8", check=True, timeout=30).stdout


def test_the_phone_is_shown_and_escaped():
    html = _card({"name": "Acme", "domain": "acme.example", "phone": "+1 555 010 2000<b>"})
    assert ">Phone</td>" in html and "+1 555 010 2000&lt;b>" in html


@pytest.mark.parametrize("phone", ["", None])
def test_no_phone_no_row(phone):
    assert ">Phone</td>" not in _card({"name": "Acme", "domain": "acme.example", "phone": phone})
