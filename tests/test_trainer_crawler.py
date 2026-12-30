"""Tests for FallbackCrawler JS-rendered page detection and Playwright fallback."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from sellbird.trainer import FallbackCrawler


def test_is_title_only_shell_detects_spa_and_skips_ssr():
    spa_html = (
        "<html><head><title>Acme AI</title></head>"
        "<body><div id='root'></div><script src='/app.js'></script></body></html>"
    )
    ssr_html = (
        "<html><head><title>Acme AI</title></head>"
        "<body><h1>Acme AI</h1>"
        "<p>Automate outbound sales workflows with verified leads and custom outreach.</p>"
        "<script src='/analytics.js'></script></body></html>"
    )
    assert FallbackCrawler._is_title_only_shell(
        spa_html, FallbackCrawler._html_to_text(spa_html)
    )
    assert not FallbackCrawler._is_title_only_shell(
        ssr_html, FallbackCrawler._html_to_text(ssr_html)
    )


@pytest.mark.asyncio
async def test_fetch_page_uses_playwright_for_title_only_spa():
    spa_html = (
        "<html><head><title>Acme AI</title></head>"
        "<body><div id='root'></div><script src='/bundle.js'></script></body></html>"
    )
    rendered_html = (
        "<html><head><title>Acme AI</title></head>"
        "<body><main><h1>Acme AI</h1>"
        "<p>Full product description rendered in the browser by React.</p>"
        "</main></body></html>"
    )
    rendered_text = FallbackCrawler._html_to_text(rendered_html)

    resp = MagicMock()
    resp.status_code = 200
    resp.headers = {"content-type": "text/html; charset=utf-8"}
    resp.text = spa_html

    client = AsyncMock()
    client.get.return_value = resp

    crawler = FallbackCrawler()
    with patch.object(
        crawler, "_render_with_playwright", AsyncMock(return_value=(rendered_html, rendered_text))
    ) as mock_pw:
        html, text = await crawler._fetch_page(client, "https://acme.example")

    mock_pw.assert_awaited_once_with("https://acme.example")
    assert "Full product description rendered in the browser by React." in text
    assert html == rendered_html
