"""The container entrypoint in deploy/: persistent home, engine restart,
backup and restore. Fictional data only; the engine runs without a Claude CLI
on PATH, so it pauses before doing anything."""

import io
import json
import os
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(os.name == "nt", reason="the container is Linux")


@pytest.fixture
def box(tmp_path):
    """The image's layout: code in one folder, the persistent home in another."""
    code, home = tmp_path / "app", tmp_path / "home"
    code.mkdir()
    for name in ("sellbird", "prompts", "skills"):
        shutil.copytree(ROOT / name, code / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("sellbird.yaml", "pyproject.toml"):
        shutil.copyfile(ROOT / name, code / name)
    shutil.copyfile(ROOT / "deploy/.docker/entrypoint.py", code / "entrypoint.py")
    user = tmp_path / "user"
    user.mkdir()
    return Box(code, home, user)


class Box:
    def __init__(self, code, home, user):
        self.code, self.home = code, home
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.env = {"PATH": "/usr/bin:/bin", "HOME": str(user), "PYTHONPATH": str(code),
                    "PYTHONUNBUFFERED": "1", "SELLBIRD_HOME": str(home),
                    "SELLBIRD_ALLOWED_HOSTS": "sales.example.com",
                    "SELLBIRD_PUBLIC_URL": "https://sales.example.com",
                    "SELLBIRD_DASHBOARD_HOST": "127.0.0.1",
                    "SELLBIRD_DASHBOARD_PORT": str(self.port)}

    def run(self, *args, **kw):
        return subprocess.run([sys.executable, str(self.code / "entrypoint.py"), *args],
                              env=self.env, capture_output=True, timeout=60, **kw)

    def python(self, source):
        return subprocess.run([sys.executable, "-c", source], env=self.env, cwd=self.code,
                              capture_output=True, text=True, timeout=60)

    def seed(self):
        done = self.run("dashboard", "--url")
        assert done.returncode == 0, done.stderr
        return done.stdout.decode()

    def set_up(self):
        self.seed()
        config = (self.home / "sellbird.yaml").read_text()
        config = config.replace("Your Company", "Example Co").replace("Your Product", "Example")
        (self.home / "sellbird.yaml").write_text(config)
        (self.home / ".env").write_text("SMTP_HOST=smtp.example.com\n")

    def start(self):
        self.log = open(self.home.parent / "log", "a+b")
        self.proc = subprocess.Popen([sys.executable, str(self.code / "entrypoint.py"), "dashboard"],
                                     env=self.env, stdout=self.log, stderr=self.log)
        for _ in range(150):
            try:
                self.call("/api/sellbird/status")
                return
            except OSError:
                assert self.proc.poll() is None, self.output()
                time.sleep(0.1)
        raise AssertionError(self.output())

    def stop(self):
        self.proc.send_signal(signal.SIGTERM)
        self.proc.wait(timeout=60)

    def output(self):
        return (self.home.parent / "log").read_text()

    def call(self, path, post=False):
        token = (self.home / "data/dashboard-token").read_text().strip()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}",
                                     data=b"{}" if post else None,
                                     headers={"Authorization": f"Bearer {token}",
                                              "Host": "sales.example.com",
                                              "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.load(r)

    def engine(self, want):
        for _ in range(100):
            status = self.call("/api/sellbird/status")
            if status["running"] == want:
                return status["pid"]
            time.sleep(0.1)
        raise AssertionError(f"engine running != {want}: {self.output()}")


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_defaults_are_copied_and_edits_survive_an_update(box):
    box.seed()
    prompt, skill = sorted((box.code / "prompts").glob("*.md"))[0], "skills/email_frameworks.md"
    assert (box.home / "prompts" / prompt.name).read_bytes() == prompt.read_bytes()
    (box.home / skill).write_text("our own rules")
    (box.home / "sellbird.local.yaml").write_text("persona: {}\n")
    # A new version ships changes to both files.
    prompt.write_text("newer prompt")
    (box.code / skill).write_text("newer skill")
    out = box.seed()
    assert (box.home / "prompts" / prompt.name).read_text() == "newer prompt"
    assert (box.home / skill).read_text() == "our own rules"
    assert f"Kept your edited {skill}" in out
    assert "Kept" not in box.seed()  # said once
    assert (box.home / "sellbird.local.yaml").read_text() == "persona: {}\n"


def test_the_home_env_reaches_the_claude_child(box):
    box.set_up()
    (box.home / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-fake-for-tests\n")
    done = box.python(
        "import sys, runpy; sys.argv=['entrypoint.py','status'];\n"
        "import sellbird.cli; sellbird.cli.main=lambda: None\n"
        "runpy.run_path('entrypoint.py', run_name='__main__')\n"
        "from sellbird.claude_runtime import runtime_env\n"
        "print(runtime_env('/')['ANTHROPIC_API_KEY'])")
    assert done.stdout.strip().endswith("sk-ant-fake-for-tests"), done.stderr


def test_the_token_is_not_logged_and_the_public_host_still_works(box):
    box.set_up()
    box.start()
    try:
        assert box.call("/api/sellbird/status")["running"] is False
    finally:
        box.stop()
    token = (box.home / "data/dashboard-token").read_text().strip()
    assert "sales.example.com" in box.output() and token not in box.output()
    assert token in box.seed()  # only when asked


def test_engine_comes_back_after_a_restart_but_not_after_stop(box):
    box.set_up()
    box.start()
    try:
        assert box.call("/api/sellbird/start", post=True)["success"]
        first = box.engine(True)
        box.stop()
        assert not alive(first)
        box.start()
        second = box.engine(True)
        assert second != first and "Engine restarted" in box.output()
        assert box.call("/api/sellbird/stop", post=True)["success"]
        box.stop()
        box.start()
        time.sleep(1)
        assert box.call("/api/sellbird/status")["running"] is False
    finally:
        box.stop()


def test_engine_comes_back_after_being_cut_off(box):
    box.set_up()
    box.start()
    try:
        box.call("/api/sellbird/start", post=True)
        pid = box.engine(True)
        for _ in range(100):   # the engine writes its PID file once it holds the lock
            if (box.home / "data/sellbird.pid").exists():
                break
            time.sleep(0.1)
        box.proc.kill()
        box.proc.wait()
        os.kill(pid, signal.SIGKILL)
        box.start()
        assert box.engine(True) != pid
    finally:
        box.stop()


def test_backup_while_running_then_restore(box):
    box.set_up()
    box.start()
    db = box.home / "data/sellbird.db"
    try:
        with sqlite3.connect(db) as conn:
            conn.execute("INSERT INTO companies (id, name) VALUES ('c1', 'Example Co')")
        made = box.run("backup")
    finally:
        box.stop()
    assert made.returncode == 0, made.stderr
    names = tarfile.open(fileobj=io.BytesIO(made.stdout)).getnames()
    assert {"data/sellbird.db", ".env", "sellbird.yaml", "data/dashboard-token"} <= set(names)
    assert names.count("data/sellbird.db") == 1 and "data/dashboard.json" not in names

    with sqlite3.connect(db) as conn:
        conn.execute("DELETE FROM companies")
    (box.home / ".env").write_text("lost=1\n")
    done = box.run("restore", input=made.stdout)
    assert done.returncode == 0, done.stderr
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT name FROM companies").fetchall() == [("Example Co",)]
    assert "smtp.example.com" in (box.home / ".env").read_text()
    kept = next((box.home / "data").glob("before-restore-*"))
    assert (kept / ".env").read_text() == "lost=1\n" and (kept / "data/sellbird.db").exists()
    box.start()
    box.stop()


def test_restore_refuses_a_running_sellbird_and_a_bad_file(box):
    box.set_up()
    box.start()
    try:
        assert box.run("restore", input=b"x").returncode == 1
    finally:
        box.stop()
    before = (box.home / ".env").read_text()
    assert box.run("restore", input=b"not an archive").returncode != 0
    empty = io.BytesIO()
    tarfile.open(fileobj=empty, mode="w:gz").close()
    assert box.run("restore", input=empty.getvalue()).returncode == 1
    assert (box.home / ".env").read_text() == before


def test_set_key_needs_a_terminal(box):
    box.seed()
    assert box.run("set-key", stdin=subprocess.DEVNULL).returncode == 2
    assert not (box.home / ".env").exists()
