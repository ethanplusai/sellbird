"""Self-hosted workspaces: separate homes behind one install and dashboard."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from sellbird import workspaces
from sellbird.config import load_config, load_env
from sellbird.state import StateManager
from sellbird.workspace_home import use_home


def _config_yaml(company: str) -> str:
    return (
        f"persona: {{name: Alex, company: {company}, role: Sales, "
        "email: alex@example.test, linkedin: '', tone: direct}\n"
        "product: {name: Widget, description: A widget, pricing: '100', "
        "key_benefits: [], objection_responses: {}}\n"
        "icp: {industries: [Roofing], company_size: '10', titles: [Owner], "
        "geography: [US]}\n"
    )


def test_default_workspace_is_the_existing_home(tmp_path):
    rows = workspaces.list_workspaces(tmp_path)
    assert [w.id for w in rows] == ["default"]
    assert rows[0].root == tmp_path
    assert workspaces.active_workspace(tmp_path).id == "default"


def test_create_switch_rename_and_delete_workspace(tmp_path):
    ws = workspaces.create_workspace("B2B Sales", tmp_path)
    assert ws.id == "b2b-sales"
    assert ws.name == "B2B Sales"
    assert ws.root == tmp_path / "workspaces" / "b2b-sales"
    assert (ws.root / "data").is_dir()
    assert (tmp_path / "data" / "workspaces.json").is_file()
    assert [w.id for w in workspaces.list_workspaces(tmp_path)] == ["default", "b2b-sales"]

    switched = workspaces.set_active_workspace("B2B Sales", tmp_path)
    assert switched.id == "b2b-sales"
    assert workspaces.active_workspace(tmp_path).id == "b2b-sales"

    renamed = workspaces.rename_workspace("b2b-sales", "Creator Outreach", tmp_path)
    assert renamed.id == "b2b-sales"
    assert renamed.name == "Creator Outreach"
    assert workspaces.find_workspace("creator outreach", tmp_path).id == "b2b-sales"

    deleted = workspaces.delete_workspace("b2b-sales", tmp_path)
    assert deleted.id == "b2b-sales"
    assert not (tmp_path / "workspaces" / "b2b-sales").exists()
    assert workspaces.active_workspace(tmp_path).id == "default"


def test_cannot_delete_default_or_duplicate_names(tmp_path):
    workspaces.create_workspace("Creator Outreach", tmp_path)
    with pytest.raises(workspaces.WorkspaceError):
        workspaces.create_workspace("creator outreach", tmp_path)
    with pytest.raises(workspaces.WorkspaceError):
        workspaces.delete_workspace("default", tmp_path)


def test_slug_collision_gets_a_suffix(tmp_path):
    first = workspaces.create_workspace("B2B Sales", tmp_path)
    second = workspaces.create_workspace("B2B Sales!", tmp_path)
    assert first.id == "b2b-sales"
    assert second.id == "b2b-sales-2"


def test_environment_can_select_a_workspace(tmp_path, monkeypatch):
    workspaces.create_workspace("Creator Outreach", tmp_path)
    monkeypatch.setenv(workspaces.ENV_WORKSPACE, "Creator Outreach")
    assert workspaces.current_workspace(tmp_path).id == "creator-outreach"
    monkeypatch.setenv(workspaces.ENV_WORKSPACE, "missing")
    with pytest.raises(workspaces.WorkspaceNotFound):
        workspaces.current_workspace(tmp_path)


def test_each_workspace_has_its_own_config_and_env(tmp_path):
    b2b = workspaces.create_workspace("B2B Sales", tmp_path)
    creator = workspaces.create_workspace("Creator Outreach", tmp_path)
    (b2b.root / "sellbird.yaml").write_text(_config_yaml("B2B Co"), encoding="utf-8")
    (creator.root / "sellbird.yaml").write_text(_config_yaml("Creator Co"), encoding="utf-8")
    (b2b.root / ".env").write_text("SMTP_HOST=smtp.b2b.example\n", encoding="utf-8")
    (creator.root / ".env").write_text("SMTP_HOST=smtp.creator.example\n", encoding="utf-8")

    with use_home(b2b.home):
        assert load_config().persona.company == "B2B Co"
        assert load_env().smtp_host == "smtp.b2b.example"
    with use_home(creator.home):
        assert load_config().persona.company == "Creator Co"
        assert load_env().smtp_host == "smtp.creator.example"


def test_workspace_local_config_wins(tmp_path):
    ws = workspaces.create_workspace("Creator Outreach", tmp_path)
    (ws.root / "sellbird.yaml").write_text(_config_yaml("Template"), encoding="utf-8")
    (ws.root / "sellbird.local.yaml").write_text(_config_yaml("Trained"), encoding="utf-8")
    with use_home(ws.home):
        assert load_config().persona.company == "Trained"


def _init_db(path):
    asyncio.run(StateManager(db_path=str(path)).init_db())


@pytest.fixture
def workspace_client(tmp_path, monkeypatch):
    import sellbird.dashboard as dash

    monkeypatch.setattr(dash, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(dash, "DB_PATH", tmp_path / "data" / "sellbird.db")
    monkeypatch.setattr(dash, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setattr(dash, "PID_FILE", tmp_path / "data" / "sellbird.pid")
    monkeypatch.setattr(dash, "LOG_FILE", tmp_path / "data" / "sellbird.log")
    monkeypatch.setattr(workspaces, "PROJECT_ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    b2b = workspaces.create_workspace("B2B Sales", tmp_path)
    creator = workspaces.create_workspace("Creator Outreach", tmp_path)
    for ws, pid in ((b2b, "p-b2b"), (creator, "p-creator")):
        db = ws.root / "data" / "sellbird.db"
        _init_db(db)
        import sqlite3
        with sqlite3.connect(db) as conn:
            conn.execute(
                "INSERT INTO prospects (id, first_name, last_name, email, email_status, status) "
                "VALUES (?, 'Dana', 'Vale', ?, 'verified', 'new')",
                (pid, f"{pid}@example.test"),
            )
    token = dash.token_store.get()
    with TestClient(dash.app, base_url="http://127.0.0.1:5555",
                    headers={"Authorization": f"Bearer {token}"}) as client:
        yield client


def test_dashboard_switches_workspaces_and_keeps_data_separate(workspace_client):
    listing = workspace_client.get("/api/workspaces").json()
    assert {w["name"] for w in listing["workspaces"]} == {
        "Default", "B2B Sales", "Creator Outreach"}

    b2b = workspace_client.get(
        "/api/prospects", headers={"X-Sellbird-Workspace": "b2b-sales"}).json()
    creator = workspace_client.get(
        "/api/prospects", headers={"X-Sellbird-Workspace": "creator-outreach"}).json()
    assert [p["id"] for p in b2b] == ["p-b2b"]
    assert [p["id"] for p in creator] == ["p-creator"]


def test_dashboard_creates_and_activates_a_workspace(workspace_client):
    created = workspace_client.post("/api/workspaces", json={"name": "New Pitch"}).json()
    assert created["success"] is True
    assert created["workspace"]["id"] == "new-pitch"
    switched = workspace_client.post(
        "/api/workspaces/switch", json={"workspace": "new-pitch"}).json()
    assert switched["success"] is True and switched["active"] == "new-pitch"


def test_unknown_workspace_header_is_refused(workspace_client):
    r = workspace_client.get("/api/prospects", headers={"X-Sellbird-Workspace": "nope"})
    assert r.status_code == 404
    assert r.json()["error"] == "workspace_not_found"
