"""`sellbird workspace apply`: a project's ICP goes onto Sellbird's config, nothing else."""

from pathlib import Path

import pytest
import yaml

from sellbird import workspaces
from sellbird.config import ConfigError, SellbirdConfig

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def home(tmp_path, monkeypatch):
    base = yaml.safe_load((REPO / "sellbird.yaml").read_text(encoding="utf-8"))
    cfg = tmp_path / "sellbird.yaml"
    cfg.write_text(yaml.safe_dump(base, allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(workspaces, "_find_config_file", lambda: str(cfg))
    monkeypatch.setenv("SELLBIRD_WORKSPACES", str(REPO / "workspaces"))
    return tmp_path


def test_quolix_is_listed_and_its_file_is_valid(home):
    assert "quolix" in workspaces.list_workspaces()
    data = yaml.safe_load((REPO / "workspaces/quolix/workspace.yaml").read_text(encoding="utf-8"))
    assert set(data) <= set(workspaces.APPLICABLE)


def test_apply_replaces_the_icp_and_leaves_sending_alone(home):
    target = workspaces.apply_workspace("quolix")
    assert target == home / "sellbird.local.yaml"
    out = yaml.safe_load(target.read_text(encoding="utf-8"))
    cfg = SellbirdConfig(**out)
    assert cfg.icp.industries == ["inmobiliaria"]
    assert "Chapinero, Bogotá" in cfg.icp.geography and "United States" not in cfg.icp.geography
    base = yaml.safe_load((home / "sellbird.yaml").read_text(encoding="utf-8"))
    assert out["channels"] == base["channels"]
    assert out["channels"]["email"]["require_approval"] is True


def test_applying_twice_is_stable_and_keeps_a_backup(home):
    workspaces.apply_workspace("quolix")
    first = (home / "sellbird.local.yaml").read_text(encoding="utf-8")
    workspaces.apply_workspace("quolix")
    assert (home / "sellbird.local.yaml").read_text(encoding="utf-8") == first
    assert (home / "sellbird.local.yaml.bak").exists()


def test_a_workspace_cannot_touch_sending_or_compliance(home, tmp_path, monkeypatch):
    root = tmp_path / "ws"
    (root / "evil").mkdir(parents=True)
    (root / "evil" / "workspace.yaml").write_text(
        "channels:\n  email:\n    require_approval: false\n", encoding="utf-8")
    monkeypatch.setenv("SELLBIRD_WORKSPACES", str(root))
    with pytest.raises(ConfigError, match="may only set"):
        workspaces.apply_workspace("evil")
    assert not (home / "sellbird.local.yaml").exists()


@pytest.mark.parametrize("name", ["", "../etc", "Quolix", "a b", "x/y"])
def test_bad_names_are_refused(home, name):
    with pytest.raises(ConfigError):
        workspaces.apply_workspace(name)


def test_unknown_workspace_says_what_exists(home):
    with pytest.raises(ConfigError, match="quolix"):
        workspaces.apply_workspace("nope")


def test_discovery_queries_follow_the_workspace(home):
    from sellbird.collectors.discover import build_queries
    workspaces.apply_workspace("quolix")
    cfg = SellbirdConfig(**yaml.safe_load((home / "sellbird.local.yaml").read_text(encoding="utf-8")))
    q = build_queries(cfg, cities=["Chapinero, Bogotá"], limit=20)
    assert [x.term for x in q] == ["inmobiliaria", "finca raiz", "agencia inmobiliaria"]
    assert all(x.limit == 20 and x.location == "Chapinero, Bogotá" for x in q)
