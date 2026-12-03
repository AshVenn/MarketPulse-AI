import asyncio

import httpx
import pytest

from backend.app.collectors.base import CollectionOptions, SourceError, SourceHttpClient
from backend.app.collectors.gdelt import GdeltCollector
from backend.app.collectors.google_news import GoogleNewsCollector
from backend.app.collectors.sec_edgar import SecEdgarCollector
from backend.app.collectors.yahoo_finance import YahooFinanceCollector
from backend.app.companies import default_companies

RSS = b"""<rss version="2.0"><channel><title>Fixture feed</title>
  <item><title>NVIDIA production rises - Example Paper</title>
    <link>https://example.test/nvidia</link><source>Example Paper</source>
    <description>&lt;p&gt;Test content&lt;/p&gt;</description>
    <pubDate>Wed, 02 Dec 2026 15:00:00 -0500</pubDate>
  </item><item><title>No link present</title></item>
</channel></rss>"""


def test_rss_parsing_and_empty_or_malformed_feeds():
    google = GoogleNewsCollector().parse(RSS, 10)
    assert google.report.status == "partial"
    assert google.report.retrieved == 2
    assert google.report.malformed == 1
    assert google.articles[0].title == "NVIDIA production rises"
    assert google.articles[0].publisher == "Example Paper"
    assert google.articles[0].description is None
    yahoo = YahooFinanceCollector().parse(RSS, 1)
    assert yahoo.report.status == "ok"
    assert "Test content" in yahoo.articles[0].description
    assert yahoo.articles[0].published_at.endswith("-0500")
    assert GoogleNewsCollector().parse(b'<rss version="2.0"><channel/></rss>', 10).report.status == "empty"
    with pytest.raises(SourceError, match="not a usable RSS"):
        YahooFinanceCollector().parse(b"<html>unavailable</html>", 10)


def test_gdelt_preserves_seen_date_without_inventing_publication_time():
    def respond(request):
        assert request.url.params["maxrecords"] == "5"
        assert request.url.params["timespan"] == "7d"
        assert "sourcelang:english" in request.url.params["query"]
        assert request.url.params["sort"] == "hybridrel"
        return httpx.Response(200, json={"articles": [{
            "title": "NVIDIA expands production", "url": "https://example.test/news",
            "seendate": "20261202T200000Z", "domain": "example.test",
        }]})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            collector = GdeltCollector(SourceHttpClient(client, retries=0, minimum_interval=0))
            result = await collector.collect(default_companies()[0], CollectionOptions(7, 5))
            assert collector.parse({"articles": []}, 5).report.status == "empty"
            with pytest.raises(SourceError, match="missing the articles array"):
                collector.parse({"articles": "bad"}, 5)
            return result

    article = asyncio.run(run()).articles[0]
    assert article.source_seen_at == "20261202T200000Z"
    assert article.publisher == "example.test"
    assert article.description is None
    assert article.published_at is None


def test_sec_parsing_selects_financial_forms_and_uses_real_accession():
    company = default_companies()[0]

    def respond(request):
        assert request.url.path.endswith("/CIK0001045810.json")
        return httpx.Response(200, json={
            "cik": 1045810, "name": "NVIDIA CORP",
            "filings": {"recent": {
                "form": ["4", "8-K", "10-Q"],
                "accessionNumber": ["0000000000-00-000000", "0000000000-26-000001", None],
                "acceptanceDateTime": [None, "2026-12-02T12:00:00.000Z", None],
            }},
        })

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            return await SecEdgarCollector(SourceHttpClient(client, 0, 0)).collect(company, CollectionOptions(7, 5))

    result = asyncio.run(run())
    assert result.report.status == "partial"
    assert result.report.retrieved == 2
    article = result.articles[0]
    assert article.publisher == "NVIDIA CORP"
    assert article.published_at == "2026-12-02T12:00:00.000Z"
    assert article.url.endswith("/1045810/000000000026000001/0000000000-26-000001-index.htm")


def test_rate_limit_respects_retry_after_and_does_not_retry_during_long_cooldown():
    attempts = 0

    def respond(request):
        nonlocal attempts
        attempts += 1
        return httpx.Response(429, headers={"Retry-After": "120"})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            source = SourceHttpClient(client, retries=2, minimum_interval=0)
            for _ in range(2):
                with pytest.raises(SourceError, match="cooldown"):
                    await source.get("https://example.test/feed", {}, "application/json")

    asyncio.run(run())
    assert attempts == 1
