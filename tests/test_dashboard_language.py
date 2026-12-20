"""The dashboard in another language: a layer loaded before app.js, on request only."""

import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_dashboard_signals import client  # noqa: F401  (fixture)

WEB = Path(__file__).resolve().parent.parent / "sellbird" / "web"
APP = '<script src="/static/app.js"></script>'
ES = '<script src="/static/lang/es.js"></script>'


def test_the_dashboard_is_english_unless_asked(client, monkeypatch):
    monkeypatch.delenv("SELLBIRD_DASHBOARD_LANG", raising=False)
    html = client.get("/").text
    assert APP in html and "/static/lang/" not in html


def test_spanish_loads_before_the_app(client, monkeypatch):
    monkeypatch.setenv("SELLBIRD_DASHBOARD_LANG", "es")
    html = client.get("/").text
    assert html.count(ES) == 1 and html.count(APP) == 1
    assert html.index(ES) < html.index(APP)


@pytest.mark.parametrize("value", ["", "xx", "ES ", "../app", "es.js", "spanish", "e"])
def test_an_unknown_language_means_english_not_a_broken_page(client, monkeypatch, value):
    monkeypatch.setenv("SELLBIRD_DASHBOARD_LANG", value)
    html = client.get("/").text
    assert APP in html
    assert ("/static/lang/" in html) == (value.strip().lower() == "es")


def test_the_layer_is_served_as_a_script(client):
    r = client.get("/static/lang/es.js")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/javascript")


def test_the_spanish_layer_translates_and_leaves_the_unknown_alone():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    script = ("const es = require(process.argv[1]);"
              "console.log(JSON.stringify([es.traducir('Unlock'), es.traducir('zzz not a dashboard string zzz')]));")
    out = subprocess.run([node, "-e", script, str(WEB / "lang" / "es.js")],
                         capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == '["Desbloquear",null]'
