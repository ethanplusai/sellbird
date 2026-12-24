"""Bing's result links are redirects; the Scout needs the site behind them."""

import base64
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from sellbird.agents.scout import Scout


def _wrapped(url: str, prefix: str = "a1") -> str:
    encoded = base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")
    return f"https://www.bing.com/ck/a?!&&p=abc123&ptn=3&u={prefix}{encoded}&ntb=1"


@pytest.mark.parametrize("url", [
    "https://example.com/",
    "http://roofing.example/about?a=1&b=2",
    "https://example.org/caf\u00e9/???>>>",  # needs the URL-safe alphabet
])
def test_the_real_url_is_unwrapped(url):
    assert Scout._unwrap_bing_link(_wrapped(url)) == url


@pytest.mark.parametrize("href", [
    "https://example.com/page",
    "https://example.com/ck/a?u=a1aHR0cHM6Ly9leGFtcGxlLm9yZw",  # not Bing
    "https://www.bing.com/ck/a?p=abc",
    "https://www.bing.com/ck/a?u=a1%%%",
    "https://www.bing.com/ck/a?u=a1_____w",
    _wrapped("https://example.com/", prefix="b2"),
    _wrapped("/videos/search?q=roofers"),
    _wrapped("javascript:alert(1)"),
    "http://[broken",
    "",
])
def test_anything_else_is_left_alone(href):
    assert Scout._unwrap_bing_link(href) == href


@pytest.mark.asyncio
async def test_a_bing_results_page_gives_company_sites():
    scout = Scout.__new__(Scout)
    link = _wrapped("https://acme.example/").replace("&", "&amp;")
    html = f"""<ol><li class="b_algo"><h2><a href="{link}">Acme</a></h2>
    <div class="b_caption"><p>Roofing in Springfield</p></div></li></ol>"""
    scout._fetch = AsyncMock(return_value=SimpleNamespace(text=html))
    assert await scout._search_bing("roofers") == [
        ("https://acme.example/", "Roofing in Springfield")]
