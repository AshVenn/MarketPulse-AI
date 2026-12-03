from datetime import UTC, datetime

import httpx
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.services import collection

FIXED_TIME = datetime(2026, 12, 3, 15, tzinfo=UTC)


class FixedDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return FIXED_TIME.astimezone(tz)


def secured_filing(cik="0000320193", issuer="Apple Inc."):
    return {
        "cik": cik, "name": issuer,
        "filings": {"recent": {
            "form": ["8-K"], "accessionNumber": ["0000000000-26-000001"],
            "acceptanceDateTime": ["2026-12-02T15:00:00Z"],
        }},
    }


def mock_app(tmp_path, monkeypatch, respond):
    monkeypatch.setattr(collection, "datetime", FixedDateTime)
    settings = Settings(_env_file=None, database_path=tmp_path / "test.sqlite3", collection_retries=0)
    return create_app(settings, http_transport=httpx.MockTransport(respond))


def test_api_collection_statistics_storage_pagination_and_validation(tmp_path, monkeypatch):
    seen_hosts = set()

    def respond(request):
        seen_hosts.add(request.url.host)
        if request.url.host == "data.sec.gov":
            return httpx.Response(200, json=secured_filing())
        title = "Apple raises iPhone production for the holiday season"
        return httpx.Response(200, json={"articles": [
            {"title": title, "url": "https://example.test/iphone?utm_medium=rss", "seendate": "20261203T100000Z", "domain": "example.test"},
            {"title": title, "url": "https://example.test/iphone?gclid=also", "seendate": "20261203T100000Z", "domain": "example.test"},
            {"title": "Apple orchard harvest revenue rises", "url": "https://example.test/orchard"},
            {"title": "Apple reports record iPhone sales", "url": "https://example.test/old", "seendate": "20261002T100000Z"},
            {"title": "Apple earnings report without a link"},
        ]})

    app = mock_app(tmp_path, monkeypatch, respond)
    with TestClient(app) as client:
        companies = client.get("/api/companies").json()
        assert companies[0]["ticker"] == "NVDA"
        assert client.post("/api/collect/UNKNOWN").status_code == 404
        assert client.get("/api/news/UNKNOWN").status_code == 404
        assert client.post("/api/collect/AAPL?lookback_days=91").status_code == 422
        assert client.post("/api/collect/AAPL?limit=0").status_code == 422
        assert client.get("/api/news/AAPL?offset=-1").status_code == 422
        assert client.get("/api/news/AAPL?source=unknown").status_code == 422

        result = client.post("/api/collect/aapl?lookback_days=7&limit=5")
        assert result.status_code == 200
        data = result.json()
        stats = data["stats"]
        assert stats["total_retrieved"] == 6
        assert stats["malformed_removed"] == 1
        assert stats["irrelevant_removed"] == 1
        assert stats["outside_lookback_removed"] == 1
        assert stats["duplicates_removed"] == 1
        assert stats["unique_count"] == stats["new_count"] == 2
        assert {row["source"]: row["status"] for row in data["sources"]} == {
            "google_news": "disabled", "yahoo_finance": "disabled", "gdelt": "partial", "sec_edgar": "ok",
        }
        gdelt = data["documents"][0]
        assert gdelt["published_at"] is None
        assert gdelt["source_seen_at"] == "2026-12-03T10:00:00Z"
        assert gdelt["description"] is None
        assert gdelt["canonical_url"] == "https://example.test/iphone"
        assert gdelt["publisher"] == "example.test"
        assert gdelt["sentiment_eligible"] is True
        assert gdelt["sentiment_text"] == gdelt["title"]

        assert client.get("/api/news/AAPL?limit=1").json()["total"] == 2
        filing = client.get("/api/news/AAPL?limit=1&offset=1").json()["documents"][0]
        assert filing["source"] == "sec_edgar"
        assert filing["sentiment_eligible"] is False
        assert filing["sentiment_text"] is None
        filtered = client.get("/api/news/AAPL?source=gdelt").json()
        assert filtered["total"] == 1
        assert filtered["documents"][0]["id"] == gdelt["id"]
        assert "/api/collect/{ticker}" in client.get("/openapi.json").json()["paths"]
        preflight = client.options("/api/collect/AAPL", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
        })
        assert preflight.status_code == 200

    assert seen_hosts == {"data.sec.gov", "api.gdeltproject.org"}


def test_timeout_leaves_other_source_available(tmp_path, monkeypatch):
    def respond(request):
        if request.url.host == "api.gdeltproject.org":
            raise httpx.ReadTimeout("simulated timeout", request=request)
        return httpx.Response(200, json=secured_filing("0001045810", "NVIDIA CORP"))

    with TestClient(mock_app(tmp_path, monkeypatch, respond)) as client:
        response = client.post("/api/collect/NVDA")
        assert response.status_code == 200
        data = response.json()
        assert data["stats"]["unique_count"] == 1
        assert data["stats"]["failed_sources"] == ["gdelt"]
        assert data["sources"][2]["error"] == "Source request timed out"


def test_invalid_and_failed_sources_return_503_and_no_fabricated_data(tmp_path, monkeypatch):
    def respond(request):
        if request.url.host == "api.gdeltproject.org":
            return httpx.Response(200, text="This is not JSON")
        return httpx.Response(403)

    with TestClient(mock_app(tmp_path, monkeypatch, respond)) as client:
        result = client.post("/api/collect/MSFT")
        assert result.status_code == 503
        assert result.json()["stats"]["failed_sources"] == ["gdelt", "sec_edgar"]
        assert result.json()["documents"] == []
        assert client.get("/api/news/MSFT").json()["total"] == 0


def test_empty_source_search_returns_success_without_invented_documents(tmp_path, monkeypatch):
    def respond(request):
        if request.url.host == "api.gdeltproject.org":
            return httpx.Response(200, json={"articles": []})
        return httpx.Response(200, json={
            "cik": "0000789019", "filings": {"recent": {"form": [], "accessionNumber": []}},
        })

    with TestClient(mock_app(tmp_path, monkeypatch, respond)) as client:
        response = client.post("/api/collect/MSFT")
        assert response.status_code == 200
        assert response.json()["documents"] == []
        assert [source["status"] for source in response.json()["sources"]][-2:] == ["empty", "empty"]
