"""People page: filtering by email status.

The filter reads a person's email status the same way the row's tag does
(emailTag), including the fallback for rows that predate email_status, so a
chip's count always matches the tags you see under it."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

APP_JS = Path(__file__).resolve().parent.parent / "sellbird" / "web" / "app.js"


def _run(expr: str) -> str:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    source = APP_JS.read_text(encoding="utf-8")
    parts = []
    for pattern in (r"^function own\(.*?^}\n", r"^const STATUS = \{.*?^\};\n", r"^function statusMeta\(.*?^}\n",
                    r"^function emailStatusOf\(.*?^}\n", r"^function emailStatusName\(.*?^}\n"):
        match = re.search(pattern, source, re.S | re.M)
        assert match, pattern
        parts.append(match.group(0))
    script = "\n".join(parts) + f"\nprocess.stdout.write(JSON.stringify({expr}));"
    out = subprocess.run([node, "-e", script], capture_output=True, text=True, encoding="utf-8",
                         check=True, timeout=30).stdout
    return json.loads(out)


def test_status_comes_from_email_status_first():
    people = [
        {"email": "a@example.com", "email_status": "verified"},
        {"email": "b@example.com", "email_status": "risky"},
        {"email": "c@example.com", "email_status": "invalid"},
        {"email": "d@example.com", "email_status": "guess", "email_verified": 1},
    ]
    assert _run(f"{json.dumps(people)}.map(emailStatusOf)") == ["verified", "risky", "invalid", "guess"]


def test_rows_without_email_status_fall_back_like_the_tag():
    people = [
        {"email": "a@example.com", "email_verified": 1},
        {"email": "b@example.com", "email_verified": 0},
        {"email": "b@example.com"},
    ]
    assert _run(f"{json.dumps(people)}.map(emailStatusOf)") == ["verified", "guess", "guess"]


def test_no_address_is_its_own_group():
    people = [{"email": "", "email_status": "verified"}, {"first_name": "Sam"}]
    assert _run(f"{json.dumps(people)}.map(emailStatusOf)") == ["none", "none"]


def test_chip_names_match_the_row_tags():
    names = _run("['verified', 'risky', 'guess', 'invalid', 'none'].map(emailStatusName)")
    assert names == ["Verified", "Catch-all", "Unverified", "Invalid", "No email"]
