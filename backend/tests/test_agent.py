from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.collectors.base import RawArticle, SourceHttpClient
from backend.app.companies import default_companies
from backend.app.config import Settings
from backend.app.news_repository import save_documents
from backend.app.schemas import NewsSource
from backend.app.services.collection import normalize_article
from backend.app.services.finbert import FinBERT, ModelUnavailable, prediction_from_probabilities

BASE = {"api.gdeltproject.org", "data.sec.gov"}
LABELS = {0: "positive", 1: "negative", 2: "neutral"}


def forbid(*args, **kwargs):
    pytest.fail("Unexpected model inference or outbound HTTP request")


def fake_predict(model, batch):
    return [prediction_from_probabilities(
        document_id, [0.1, 0.7, 0.2] if "decline" in text else [0.8, 0.1, 0.1], LABELS,
        model.revision, datetime.now(UTC),
    ) for document_id, text in batch]


def create(tmp_path, monkeypatch, respond=forbid, *, min_sample=10, retries=0):
    # Keep the production HTTP client, finite retries and shared cooldown logic.
    monkeypatch.setattr(main, "SourceHttpClient", lambda client, retries, minimum_interval:
                        SourceHttpClient(client, retries, minimum_interval=0))
    monkeypatch.setattr(FinBERT, "predict", fake_predict)
    settings = Settings(_env_file=None, database_path=tmp_path / "agent.sqlite3",
                        sentiment_min_sample=min_sample, collection_retries=retries)
    return main.create_app(settings, http_transport=httpx.MockTransport(respond))


def gdelt_article(slug, title):
    return {"title": title, "url": f"https://example.test/{slug}", "domain": "example.test",
            "seendate": (datetime.now(UTC) - timedelta(hours=1)).strftime("%Y%m%dT%H%M%SZ")}


def sec_filing():
    return {"cik": "0000789019", "name": "Microsoft Corporation", "filings": {"recent": {
        "form": ["8-K"], "accessionNumber": ["0000000000-26-000001"],
        "acceptanceDateTime": [(datetime.now(UTC) - timedelta(hours=2)).isoformat()],
    }}}


def seed(app, title, slug, *, source=NewsSource.GDELT, age=1):
    now = datetime.now(UTC)
    article = normalize_article(RawArticle(title, f"https://example.test/{slug}", publisher="example.test",
                                            published_at=(now - timedelta(days=age)).isoformat()),
                                default_companies()[2], source, now)
    save_documents(app.state.database, [article])


def run(client, **params):
    response = client.post("/api/agent/run/msft", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def nodes(result):
    return [item["node"] for item in result["trace"]]


def test_cached_predictions_reused_and_persisted_across_restarts(tmp_path, monkeypatch):
    app = create(tmp_path, monkeypatch, min_sample=2)
    with TestClient(app) as client:
        seed(app, "Microsoft raises sales forecast after strong revenue", "positive")
        seed(app, "Microsoft sees revenue decline in cloud business", "negative")
        seed(app, "Microsoft investors see earlier sales forecast", "old", age=80)
        seed(app, "Microsoft SEC filing on revenue and earnings", "filing", source=NewsSource.SEC_EDGAR)
        assert client.post("/api/analyze/MSFT").json()["summary"]["scored_documents"] == 3
        seed(app, "Microsoft announces expanded supply chain investment", "pending")
        monkeypatch.setattr(FinBERT, "predict", forbid)
        result = run(client, collection_mode="automatic", max_documents=3, lookback_days=30)
        assert nodes(result) == ["inspect_data", "aggregate", "assess_evidence", "prepare_evidence"]
        assert result["status"] == "completed" and result["collection_rounds"] == []
        assert result["trace"][0]["decision"] == "use_stored"
        quality = result["evidence_quality"]
        assert quality["available_documents"] == 4 and quality["selected_documents"] == 3
        assert quality["scored_documents"] == 2 and quality["eligible_documents"] == 3
        assert quality["opposing_sentiment_labels"] and quality["scored_publishers"] == 1
        assert all(step["started_at"] <= step["finished_at"] and step["duration_ms"] >= 0 for step in result["trace"])
        assert all(doc["kind"] == "scored_headline" for doc in result["evidence"]["documents"])

    with TestClient(create(tmp_path, monkeypatch, min_sample=2)) as client:
        assert client.get(f"/api/agent/runs/{result['run_id']}").json() == result
        page = client.get("/api/agent/runs?ticker=msft&limit=1").json()
        assert page["total"] == 1 and page["runs"][0]["run_id"] == result["run_id"]
        assert client.get("/api/agent/runs?offset=1").json()["runs"] == []
        assert client.get("/api/agent/runs?ticker=AAPL").json()["total"] == 0


@pytest.mark.parametrize("sec_status,expected", [(200, "completed"), (503, "partial")])
def test_automatic_collection_reuses_real_adapters_and_separates_context(tmp_path, monkeypatch, sec_status, expected):
    hosts = set()

    def respond(request):
        hosts.add(request.url.host)
        if request.url.host == "data.sec.gov":
            return httpx.Response(sec_status, json=sec_filing())
        assert request.url.params["sort"] == "hybridrel"
        return httpx.Response(200, json={"articles": [
            gdelt_article("first", "Microsoft shares jump after quarterly earnings announcement"),
            gdelt_article("second", "Microsoft revenues grow as Azure sales rise"),
        ]})

    with TestClient(create(tmp_path, monkeypatch, respond, min_sample=2)) as client:
        result = run(client, collection_mode="automatic", lookback_days=7)
        assert result["status"] == expected and hosts == BASE
        assert nodes(result) == ["inspect_data", "collect", "inspect_data", "analyze_sentiment", "aggregate",
                                 "assess_evidence", "prepare_evidence"]
        assert len(result["collection_rounds"]) == 1
        assert {item["source"] for item in result["collection_rounds"][0]["sources"]} == {"gdelt", "sec_edgar"}
        assert result["evidence_quality"]["scored_without_publication_date"] == 2
        assert result["evidence_quality"]["scored_publication_dates"] == 0
        evidence = result["evidence"]["documents"]
        assert {doc["url"] for doc in evidence if doc["prediction"]} == {"https://example.test/first", "https://example.test/second"}
        assert len({doc["document_id"] for doc in evidence}) == len(evidence)
        if sec_status == 200:
            filing = next(doc for doc in evidence if doc["source"] == "sec_edgar")
            assert filing["kind"] == "context_only" and filing["prediction"] is None
        else:
            assert result["source_failures"][0]["http_status"] == 503


def test_rate_limit_stops_retries_and_follow_up_and_keeps_cooldown(tmp_path, monkeypatch):
    attempts = []

    def respond(request):
        if request.url.host == "data.sec.gov":
            return httpx.Response(200, json=sec_filing())
        attempts.append(request.url)
        return httpx.Response(429, headers={"Retry-After": "120"})

    with TestClient(create(tmp_path, monkeypatch, respond, retries=2)) as client:
        for _ in range(2):
            result = run(client, collection_mode="automatic")
            assert result["status"] == "insufficient_data"
            assert result["source_failures"][0]["http_status"] == 429
            assert result["source_failures"][0]["retry_after_seconds"] > 0
            assert len(result["collection_rounds"]) == 1 and "collect_follow_up" not in nodes(result)
            assert "rate limited" in result["trace"][-2]["reason"]
            assert result["evidence"]["sentiment"]["mean_sentiment"] is None
            assert result["evidence"]["documents"][0]["source"] == "sec_edgar"
        assert len(attempts) == 1


def test_follow_up_changes_sort_and_exhausts_budget_without_rescoring(tmp_path, monkeypatch):
    queries, texts = [], []

    def respond(request):
        if request.url.host == "data.sec.gov":
            return httpx.Response(200, json=sec_filing())
        order = request.url.params["sort"]
        queries.append(order)
        articles = [gdelt_article("same", "Microsoft earnings jump as datacenter sales grow")]
        if order == "datedesc":
            articles.append(gdelt_article("new", "Microsoft cloud revenue grows this quarter"))
        return httpx.Response(200, json={"articles": articles})

    app = create(tmp_path, monkeypatch, respond)

    def track(model, batch):
        texts.extend(text for _, text in batch)
        return fake_predict(model, batch)

    monkeypatch.setattr(FinBERT, "predict", track)
    with TestClient(app) as client:
        result = run(client, collection_mode="automatic", max_documents=3)
        assert queries == ["hybridrel", "datedesc"]
        assert len(texts) == len(set(texts)) == 2
        assert [round_["strategy"] for round_ in result["collection_rounds"]] == ["relevance", "recency"]
        assert nodes(result).count("collect_follow_up") == 1
        assert nodes(result).count("analyze_sentiment") == 2
        assert result["status"] == "insufficient_data"
        assert result["evidence_quality"]["scored_documents"] == 2
        assert "budget is exhausted" in result["trace"][-2]["reason"]


def test_offline_empty_request_errors_and_local_inference(tmp_path, monkeypatch):
    app = create(tmp_path, monkeypatch)
    with TestClient(app) as client:
        empty = run(client)
        assert empty["status"] == "insufficient_data"
        assert empty["evidence"]["documents"] == [] and empty["evidence"]["sentiment"]["mean_sentiment"] is None
        assert empty["collection_rounds"] == []
        assert client.post("/api/agent/run/MSFT?refresh=true").status_code == 422
        assert client.post("/api/agent/run/MSFT?lookback_days=0").status_code == 422
        assert client.post("/api/agent/run/MSFT?max_documents=51").status_code == 422
        assert client.post("/api/agent/run/MSFT?collection_mode=invalid").status_code == 422
        assert client.post("/api/agent/run/UNKNOWN").status_code == 404
        assert client.get("/api/agent/runs/not-uuid").status_code == 422
        assert client.get(f"/api/agent/runs/{uuid4()}").status_code == 404
        seed(app, "Microsoft revenue rises above forecast in cloud division", "topic")
        scored = run(client)
        assert nodes(scored) == ["inspect_data", "analyze_sentiment", "aggregate", "assess_evidence", "prepare_evidence"]
        assert scored["collection_rounds"] == [] and scored["evidence_quality"]["scored_documents"] == 1


def test_refresh_keeps_current_scores_and_handles_local_model_failure(tmp_path, monkeypatch):
    sources = []

    def respond(request):
        sources.append(request.url.host)
        return httpx.Response(200, json=sec_filing() if request.url.host == "data.sec.gov" else {"articles": []})

    app = create(tmp_path, monkeypatch, respond, min_sample=1)
    with TestClient(app) as client:
        seed(app, "Microsoft raises profit forecast after demand increases", "scored")
        assert run(client)["status"] == "completed"
        monkeypatch.setattr(FinBERT, "predict", forbid)
        refreshed = run(client, collection_mode="automatic", refresh=True)
        assert set(sources) == BASE and refreshed["status"] == "completed"
        assert "analyze_sentiment" not in nodes(refreshed)
        assert refreshed["trace"][0]["reason"] == "Explicit refresh requested."

        def missing(model, batch):
            raise ModelUnavailable("Missing local snapshot")

        app.state.sentiment.min_sample = 2
        seed(app, "Microsoft revenues rise on stronger software sales", "unscored")
        monkeypatch.setattr(FinBERT, "predict", missing)
        result = run(client)
        assert result["status"] == "insufficient_data"
        assert result["evidence_quality"]["scored_documents"] == 1
        assert "Missing local snapshot" in result["warnings"]


def test_automatic_mode_rescores_stale_prediction_without_collecting(tmp_path, monkeypatch):
    app = create(tmp_path, monkeypatch, min_sample=1)
    with TestClient(app) as client:
        seed(app, "Microsoft raises profit forecast after demand increases", "stale")
        original = run(client)["evidence"]["sentiment"]["model_revision"]
        app.state.sentiment.model.revision = "b" * 40
        fresh = run(client, collection_mode="automatic")
        assert fresh["collection_rounds"] == [] and fresh["status"] == "completed"
        assert fresh["trace"][0]["decision"] == "score_missing"
        assert fresh["evidence"]["sentiment"]["model_revision"] != original
        assert fresh["evidence"]["documents"][0]["prediction"]["model_revision"] == "b" * 40
