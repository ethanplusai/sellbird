"""Discovery keys typed on the dashboard instead of into .env by hand."""

import pytest
from fastapi.testclient import TestClient

from sellbird import dashboard
from sellbird.collectors.discover import PROVIDERS


@pytest.fixture
def client(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("# mine\nSERPER_API_KEY=old\n")
    monkeypatch.setattr(dashboard, "ENV_FILE", env)
    for key in dashboard._discovery_env_keys() + ["FIRECRAWL_API_KEY"]:
        monkeypatch.setenv(key, "")     # restored after, whatever a save puts there
    with TestClient(dashboard.app, base_url="http://127.0.0.1:5555",
                    headers={"Authorization": f"Bearer {dashboard.token_store.get()}"}) as c:
        c.env = env
        yield c


def test_every_source_that_needs_a_key_can_be_given_one(client):
    keys = {k.upper() for p in PROVIDERS.values() for k in p.env_keys}
    assert {"THEIRSTACK_API_KEY", "DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD", "SERPER_API_KEY"} <= keys
    r = client.post("/api/settings/env", json={k: f"value-{k}" for k in keys})
    assert r.json()["success"] is True
    text = client.env.read_text()
    assert text.startswith("# mine\n") and "SERPER_API_KEY=old" not in text
    assert all(f"{k}=value-{k}" in text for k in keys)


def test_a_saved_key_makes_the_source_ready_and_is_never_sent_back(client):
    def theirstack():
        r = client.get("/api/discover/providers")
        assert "ts-secret" not in r.text
        return next(p for p in r.json()["providers"] if p["key"] == "theirstack")

    assert theirstack()["configured"] is False
    client.post("/api/settings/env", json={"THEIRSTACK_API_KEY": "ts-secret"})
    assert theirstack()["configured"] is True


def test_the_firecrawl_key_is_shown_only_as_set(client):
    client.post("/api/settings/env", json={"FIRECRAWL_API_KEY": "fc-secret"})
    r = client.get("/api/settings")
    assert r.json()["firecrawl_api_key_set"] is True and "fc-secret" not in r.text


def test_other_names_are_still_ignored(client):
    client.post("/api/settings/env", json={"PATH": "x", "SELLBIRD_ANYTHING": "y"})
    assert client.env.read_text() == "# mine\nSERPER_API_KEY=old\n"
