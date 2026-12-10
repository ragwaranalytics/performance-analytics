from fastapi.testclient import TestClient

from fund_research_api.main import app, parse_rss

client = TestClient(app)


def test_health_read_only():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["mode"] == "research-prototype"


def test_unknown_fund_fails_closed():
    response = client.get("/api/funds/INVALID/news")
    assert response.status_code == 404


def test_parse_rss_attribution_and_deduplication():
    feed = b"""<?xml version="1.0"?>
    <rss><channel>
      <item><title>Example filing</title><link>https://news.google.com/rss/articles/123</link>
      <source>Example Publisher</source><pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate></item>
      <item><title>Duplicate</title><link>https://news.google.com/rss/articles/123</link></item>
      <item><title>Unsafe</title><link>javascript:alert(1)</link></item>
    </channel></rss>"""
    result = parse_rss(feed)
    assert len(result) == 1
    assert result[0]["title"] == "Example filing"
    assert result[0]["source"] == "Example Publisher"
    assert result[0]["published_at"].startswith("2026-12-08T10:00")


def test_oversized_feed_rejected():
    import pytest
    with pytest.raises(ValueError, match="too large"):
        parse_rss(b"x" * 250001)


def test_homepage_and_explorer_served():
    assert client.get("/").status_code == 200
    page = client.get("/fund-explorer.html")
    assert page.status_code == 200
    assert "SYNTHETIC DEMONSTRATION DATA" in page.text
