"""Read-only US fund research API. Headlines come from a permitted public RSS feed.

The API does not generate articles, scrape paywalls, accept arbitrary URLs,
calculate investment performance, or represent demo values as real returns.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from time import monotonic
from urllib.parse import quote
from xml.etree import ElementTree

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

FUND_NAMES = {
    "SPY": "SPDR S&P 500 ETF Trust",
    "VTI": "Vanguard Total Stock Market ETF",
    "QQQ": "Invesco QQQ Trust",
    "AGG": "iShares Core U.S. Aggregate Bond ETF",
    "ESGU": "iShares ESG Aware MSCI USA ETF",
}
CACHE_SECONDS = 900
_cache: dict[str, tuple[float, list[dict[str, str]]]] = {}

app = FastAPI(title="Ragwar US Fund Research", version="0.1.0")


def parse_rss(xml_content: bytes) -> list[dict[str, str]]:
    """Parse small bounded RSS response, preserving attributed source links."""
    if len(xml_content) > 250_000:
        raise ValueError("RSS response too large")
    root = ElementTree.fromstring(xml_content)
    result: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        publisher = item.find("source")
        source = (publisher.text or "").strip() if publisher is not None else ""
        date_text = (item.findtext("pubDate") or "").strip()
        if not title or not link.startswith("https://news.google.com/") or link in seen:
            continue
        try:
            published = parsedate_to_datetime(date_text)
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
            published_at = published.astimezone(timezone.utc).isoformat()
        except (ValueError, TypeError, IndexError):
            published_at = ""
        seen.add(link)
        result.append({
            "title": title[:300],
            "url": link,
            "source": source[:120] or "Google News RSS",
            "published_at": published_at,
        })
        if len(result) >= 10:
            break
    return result


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": "research-prototype"}


@app.get("/api/funds/{ticker}/news")
async def fund_news(ticker: str) -> dict[str, object]:
    ticker = ticker.upper()
    name = FUND_NAMES.get(ticker)
    if not name:
        raise HTTPException(status_code=404, detail="Unknown fund identifier")
    now = monotonic()
    cached = _cache.get(ticker)
    if cached and now-cached[0] < CACHE_SECONDS:
        return {"ticker": ticker, "items": cached[1], "source": "Google News RSS", "cached": True}
    query = quote('"' + name + '" ETF')
    url = "https://news.google.com/rss/search?q=" + query + "&hl=en-US&gl=US&ceid=US:en"
    try:
        async with httpx.AsyncClient(
            timeout=8.0, follow_redirects=False,
            headers={"User-Agent": "RagwarAnalyticsResearchPrototype/0.1"}
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
        items = parse_rss(response.content)
    except (httpx.HTTPError, ValueError, ElementTree.ParseError) as exc:
        raise HTTPException(status_code=503, detail="News provider unavailable") from exc
    _cache[ticker] = (now, items)
    return {"ticker": ticker, "items": items, "source": "Google News RSS", "cached": False}


# Serve the existing static frontend and explorer from the same origin.
FRONTEND = Path(__file__).resolve().parents[1] / "client_frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="frontend")
