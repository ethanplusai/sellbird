"""The .env read is the one in the Sellbird home, never the checkout's.

Each test runs a copy of the package in a fresh process, because the home is
decided at import and python-dotenv's own search starts from the calling
file's folder.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

CHECKOUT_ENV = "SERPER_API_KEY=checkout-serper\nSMTP_USERNAME=checkout@example.com\n"
HOME_ENV_TEXT = "SERPER_API_KEY=home-serper\n"

LOAD_ENV = """
from sellbird.config import load_env
env = load_env()
print(env.serper_api_key + "|" + env.smtp_username)
"""

TRAINER = """
import asyncio, os
from sellbird.trainer import Trainer
asyncio.run(Trainer().train(""))
print(os.getenv("SERPER_API_KEY", "") + "|" + os.getenv("SMTP_USERNAME", ""))
"""


@pytest.fixture
def folders(tmp_path):
    """A source checkout and a second business's home, each with its own .env."""
    checkout, home = tmp_path / "checkout", tmp_path / "home"
    shutil.copytree(ROOT / "sellbird", checkout / "sellbird",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "pyproject.toml", checkout)
    home.mkdir()
    (checkout / ".env").write_text(CHECKOUT_ENV, encoding="utf-8")
    (home / ".env").write_text(HOME_ENV_TEXT, encoding="utf-8")
    return checkout, home


def _run(folders, code, **extra):
    checkout, home = folders
    script = checkout.parent / "run.py"
    script.write_text(code, encoding="utf-8")
    env = {k: v for k, v in os.environ.items()
           if k not in ("SERPER_API_KEY", "SMTP_USERNAME")}
    env.update(PYTHONPATH=str(checkout), SELLBIRD_HOME=str(home), **extra)
    done = subprocess.run([sys.executable, str(script)], cwd=checkout.parent, env=env,
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip().splitlines()[-1]


@pytest.mark.parametrize("code", [LOAD_ENV, TRAINER], ids=["load_env", "trainer"])
def test_reads_the_home_env_not_the_checkouts(folders, code):
    assert _run(folders, code) == "home-serper|"


@pytest.mark.parametrize("code", [LOAD_ENV, TRAINER], ids=["load_env", "trainer"])
def test_process_environment_wins(folders, code):
    assert _run(folders, code, SERPER_API_KEY="shell-serper") == "shell-serper|"


def test_saving_a_key_keeps_other_process_variables(tmp_path, monkeypatch):
    from sellbird import dashboard

    env_file = tmp_path / ".env"
    env_file.write_text("SERPER_API_KEY=file-serper\n", encoding="utf-8")
    monkeypatch.setattr(dashboard, "ENV_FILE", env_file)
    monkeypatch.setenv("SERPER_API_KEY", "shell-serper")
    monkeypatch.setenv("HUNTER_API_KEY", "old-hunter")

    dashboard._write_env_file({"HUNTER_API_KEY": "new-hunter"})

    assert os.environ["SERPER_API_KEY"] == "shell-serper"
    assert os.environ["HUNTER_API_KEY"] == "new-hunter"
