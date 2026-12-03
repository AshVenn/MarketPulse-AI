from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update

from backend.app.collectors.base import RawArticle
from backend.app.companies import default_companies
from backend.app.config import FINBERT_REVISION, Settings
from backend.app.main import create_app
from backend.app.news_repository import articles, save_documents
from backend.app.schemas import NewsSource
from backend.app.sentiment_repository import attempts, read_analysis
from backend.app.services.collection import normalize_article
from backend.app.services.finbert import FinBERT, ModelUnavailable, prediction_from_probabilities, read_labels

NOW = datetime(2026, 12, 3, tzinfo=UTC)
LABELS = read_labels({"0": "Neutral", "1": "POSITIVE", "2": "negative"})


def test_probabilities_follow_actual_label_order():
    result = prediction_from_probabilities("doc", [0.2, 0.1, 0.7], LABELS, FINBERT_REVISION, NOW)
    assert result.predicted_label == "negative"
    assert result.probability_neutral == 0.2
    assert result.confidence == 0.7
    assert result.sentiment_score == pytest.approx(-0.6)
    with pytest.raises(ValueError, match="sum to one"):
        prediction_from_probabilities("doc", [0.2, 0.2, 0.2], LABELS, FINBERT_REVISION, NOW)
    with pytest.raises(ValueError, match="class labels"):
        read_labels({0: "yes", 1: "no", 2: "neutral"})


def test_cpu_batching_softmax_and_inference_mode(monkeypatch):
    import torch

    calls = []

    def tokenizer(texts, **kwargs):
        calls.append(texts)
        assert kwargs == {"padding": True, "truncation": True, "max_length": 128, "return_tensors": "pt"}
        return {"input_ids": texts}

    def model(input_ids):
        assert torch.is_inference_mode_enabled()
        return SimpleNamespace(logits=torch.tensor([[0.0, 2.0, 1.0]] * len(input_ids)))

    monkeypatch.setattr(FinBERT, "load", lambda self: (tokenizer, model, LABELS, FINBERT_REVISION))
    result = FinBERT(FINBERT_REVISION, 2, 128).predict([("1", "a"), ("2", "b"), ("3", "c")])
    assert calls == [["a", "b"], ["c"]]
    assert all(item.predicted_label == "positive" for item in result)
    assert result[0].confidence == pytest.approx(0.665241)


def test_concurrent_model_load_reuses_one_local_snapshot(monkeypatch, tmp_path):
    import huggingface_hub
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    revision = "a" * 40
    loads = []
    tokenizer = object()

    class FakeModel:
        config = SimpleNamespace(id2label=LABELS)

        def to(self, device):
            assert device == "cpu"
            return self

        def eval(self):
            loads.append("eval")

    def snapshot(name, **options):
        assert name == "ProsusAI/finbert"
        assert options == {"revision": revision, "local_files_only": True}
        loads.append("snapshot")
        return tmp_path / revision

    def load_tokenizer(path, **options):
        assert path.name == revision
        assert options == {"local_files_only": True, "trust_remote_code": False}
        return tokenizer

    def load_model(path, **options):
        assert path.name == revision
        assert options == {"local_files_only": True, "trust_remote_code": False, "use_safetensors": True}
        loads.append("model")
        return FakeModel()

    monkeypatch.setattr(huggingface_hub, "snapshot_download", snapshot)
    monkeypatch.setattr(AutoTokenizer, "from_pretrained", load_tokenizer)
    monkeypatch.setattr(AutoModelForSequenceClassification, "from_pretrained", load_model)
    with ThreadPoolExecutor(max_workers=4) as executor:
        models = list(executor.map(lambda _: FinBERT(revision, 8, 128).load(), range(4)))
    assert loads == ["snapshot", "model", "eval"]
    assert all(model is models[0] for model in models)


def seed(engine):
    company = default_companies()[2]
    dated = "2026-12-02T12:00:00Z"
    examples = [
        (NewsSource.GDELT, "Microsoft shares rise after strong quarterly earnings", dated, "release"),
        (NewsSource.YAHOO_FINANCE, "Microsoft shares rise after strong quarterly earnings", dated, "release"),
        (NewsSource.GDELT, "Microsoft posts revenue and operating profit forecast", None, "forecast"),
        (NewsSource.SEC_EDGAR, "Microsoft SEC form with annual revenue and earnings", dated, "filing"),
    ]
    docs = [normalize_article(RawArticle(title, f"https://example.test/{slug}", publisher="Example",
                                         published_at=day), company, source, NOW)
            for source, title, day, slug in examples]
    save_documents(engine, docs)


def fake_predict(self, batch):
    return [prediction_from_probabilities(document_id, [0.8, 0.1, 0.1], LABELS, self.revision, NOW)
            for document_id, _ in batch]


def test_analysis_routes_persistence_idempotency_and_force(tmp_path, monkeypatch):
    calls = []

    def record_inputs(self, batch):
        calls.extend(batch)
        return fake_predict(self, batch)

    monkeypatch.setattr(FinBERT, "predict", record_inputs)
    app = create_app(Settings(_env_file=None, database_path=tmp_path / "data.sqlite3"))
    with TestClient(app) as client:
        seed(app.state.database)
        url = "/api/sentiment/MSFT"
        before = client.get(url).json()
        assert before["status"] == "insufficient_data" and before["mean_sentiment"] is None
        assert before["eligible_unscored_documents"] == 2 and before["context_only_documents"] == 1
        assert client.post("/api/analyze/MSFT?date_from=2026-12-03&date_to=2026-12-02").status_code == 422
        assert client.get("/api/sentiment/UNKNOWN").status_code == 404

        first = client.post("/api/analyze/MSFT").json()
        assert {text for _, text in calls} == {"Microsoft shares rise after strong quarterly earnings",
                                               "Microsoft posts revenue and operating profit forecast"}
        assert len(first["predictions"]) == 2
        summary = first["summary"]
        assert summary["coverage"] == 1 and summary["label_counts"]["neutral"] == 2
        assert summary["label_percentages"]["neutral"] == 100
        assert summary["mean_sentiment"] == 0 and summary["mean_confidence"] == 0.8
        assert summary["by_source"]["gdelt"]["scored_documents"] == 2
        assert summary["by_source"]["yahoo_finance"]["scored_documents"] == 1
        assert summary["by_source"]["sec_edgar"]["scored_documents"] == 0
        assert summary["by_publisher"]["Example"]["scored_documents"] == 2
        assert summary["by_publication_date"]["2026-12-02"]["scored_documents"] == 1
        assert client.get(url + "?date_to=2026-12-02").json()["scored_documents"] == 1
        assert client.get(url + "/documents?label=neutral&limit=1&offset=1").json()["total"] == 2
        assert client.get(url + "/documents?status=context_only").json()["total"] == 1

        repeat = client.post("/api/analyze/MSFT").json()
        assert repeat["skipped_cached"] == 2 and repeat["predictions"] == [] and len(calls) == 2
        forced = client.post("/api/analyze/MSFT?force=true").json()
        assert len(forced["predictions"]) == 2 and len(calls) == 4
        with app.state.database.connect() as conn:
            assert conn.execute(select(func.count()).select_from(attempts)).scalar_one() == 2
            assert conn.exec_driver_sql("PRAGMA foreign_key_check").all() == []

        stale_revision = read_analysis(app.state.database, "MSFT", "0" * 40, 128, None, None)
        assert all(item.prediction is None for item in stale_revision)
        stale_limits = read_analysis(app.state.database, "MSFT", FINBERT_REVISION, 64, None, None)
        assert all(item.prediction is None for item in stale_limits)
        with app.state.database.begin() as conn:
            conn.execute(update(articles).where(articles.c.id == calls[0][0]).values(
                title="Microsoft announces strong sales with revised revenue guidance",
            ))
        assert client.get(url).json()["scored_documents"] == 1
        updated = client.post("/api/analyze/MSFT").json()
        assert len(updated["predictions"]) == 1 and updated["summary"]["scored_documents"] == 2


def test_model_unavailable_and_failed_batch_are_distinct(tmp_path, monkeypatch):
    app = create_app(Settings(_env_file=None, database_path=tmp_path / "data.sqlite3"))

    def unavailable(self, batch):
        raise ModelUnavailable("Cached FinBERT not found")

    monkeypatch.setattr(FinBERT, "predict", unavailable)
    with TestClient(app) as client:
        assert client.post("/api/analyze/MSFT").status_code == 200
        seed(app.state.database)
        assert client.post("/api/analyze/MSFT").status_code == 503
        assert client.get("/api/sentiment/MSFT").json()["failed_documents"] == 0

        def broken(self, batch):
            raise RuntimeError("inference error")

        monkeypatch.setattr(FinBERT, "predict", broken)
        response = client.post("/api/analyze/MSFT").json()
        assert len(response["failures"]) == 2
        assert response["summary"]["failed_documents"] == 2
        assert response["summary"]["mean_sentiment"] is None
        assert client.get("/api/sentiment/MSFT/documents?status=failed").json()["total"] == 2
        monkeypatch.setattr(FinBERT, "predict", fake_predict)
        assert client.post("/api/analyze/MSFT").json()["summary"]["scored_documents"] == 2
        monkeypatch.setattr(FinBERT, "predict", broken)
        forced_failure = client.post("/api/analyze/MSFT?force=true").json()
        assert len(forced_failure["failures"]) == 2
        assert forced_failure["summary"]["scored_documents"] == 2
