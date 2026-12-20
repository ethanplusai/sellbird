"""The sellbird-sfa-skills plugin stays in step with skills/ and parses."""

import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "sellbirdSFA-skills"


def test_generated_skills_are_up_to_date():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_sfa_plugin.py"), "--check"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


def test_every_skill_has_valid_frontmatter():
    skills = sorted(PLUGIN.glob("skills/*/SKILL.md"))
    assert len(skills) >= 16
    for path in skills:
        front = yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])
        assert front["name"] == path.parent.name
        assert 0 < len(front["description"]) <= 1024


def test_manifests_parse_and_point_at_the_plugin():
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    entry = next(p for p in market["plugins"] if p["name"] == manifest["name"])
    assert (ROOT / entry["source"]).resolve() == PLUGIN.resolve()
