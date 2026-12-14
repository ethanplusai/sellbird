"""load_env reads the home folder's .env, not one found by searching up from the package."""

from sellbird import config


def test_load_env_reads_the_home_env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / ".env").write_text("TINYFISH_API_KEY=key-from-home\n", encoding="utf-8")
    monkeypatch.setattr(config, "PROJECT_ROOT", home)
    monkeypatch.delenv("TINYFISH_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)

    assert config.load_env().tinyfish_api_key == "key-from-home"
