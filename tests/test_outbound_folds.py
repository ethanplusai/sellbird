"""Outbound's sections fold, and start folded: Drafts, Approved and scheduled,
Recently sent, Didn't send, and what the agent did there. One you open stays
open when the screen refreshes."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "sellbird" / "web" / "app.js"


def _run(expr):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    source = APP.read_text(encoding="utf-8")
    parts = []
    for pattern in (r"^function escHtml\(.*?^}\n", r"^const _folds = .*?\n", r"^function fold\(.*?^}\n"):
        match = re.search(pattern, source, re.S | re.M)
        assert match, pattern
        parts.append(match.group(0))
    script = "\n".join(parts) + f"\nprocess.stdout.write(String({expr}));"
    return subprocess.run([node, "-e", script], capture_output=True, text=True, encoding="utf-8",
                          check=True, timeout=30).stdout


def test_a_section_starts_folded():
    html = _run("fold('ob-drafts', 'Drafts', '<p>body</p>')")
    assert html.startswith('<details class="sec fold" id="ob-drafts"')
    assert " open" not in html.split(">")[0]
    assert "<summary><h2>Drafts</h2></summary><p>body</p></details>" in html


def test_a_section_you_opened_stays_open_on_refresh():
    html = _run("(_folds.add('ob-drafts'), fold('ob-drafts', 'Drafts', ''))")
    assert " open " in html.split(">")[0]


def test_every_outbound_section_goes_through_fold():
    source = APP.read_text(encoding="utf-8")
    for sec in ("'ob-drafts'", "'ob-' + title.toLowerCase()", "'ob-log'"):
        assert f"fold({sec}" in source, sec


def test_approve_all_lives_inside_drafts_never_on_its_folded_title():
    """Owner 2026-12-21: «El botón de Approve all 162 quedó suelto fuera de Drafts»."""
    source = APP.read_text(encoding="utf-8")
    desk = re.search(r"^function renderDesk\(.*?^}\n", source, re.S | re.M).group(0)
    head, body = desk.split("fold('ob-drafts',", 1)[1].split("'</span>',", 1)
    assert "outboxApproveAll" not in head
    assert "outboxApproveAll" in body


def test_risky_approve_all_lives_inside_risky_never_on_its_folded_title():
    """Owner 2026-12-22: «el botón Aprobar todos está mal ubicado... cuando está contraída
    la sección se ve el botón»."""
    source = APP.read_text(encoding="utf-8")
    helper = re.search(r"const table = \(title, rows, cols, action, bulk[^)]*\) => \{.*?\n  \};", source, re.S).group(0)
    head = re.search(r"const head = .*?;\n", helper).group(0)
    assert "bulk" not in head and "bulk" in helper.split("let h =", 1)[1].split(";", 1)[0]
    risky = source.split("table('Risky', data.risky,", 1)[1].split("table('Recently sent'", 1)[0]
    action, bulk = risky.split("\n    ], ", 1)[1].split(", '<button", 1)
    assert action.strip() == "''" and "riskyApproveAll()" in bulk
