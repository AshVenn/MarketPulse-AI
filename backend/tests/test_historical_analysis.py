import csv
import json
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from backend.tests.test_agent import seed
from backend.tests.test_reports import english_draft, make_app, reply
from scripts.import_historical_news import import_file


def sample_file(tmp_path):
    rows = [
        ("day-only", "MSFT", "2024-01-08", "Microsoft raises sales forecast after strong demand"),
        ("timestamp", "MSFT", "2024-01-11T00:30:00+01:00", "Microsoft announces expansion of manufacturing"),
        ("old", "MSFT", "2024-01-07", "Microsoft warns investors about slowing sales"),
        ("future", "MSFT", "2024-01-11T00:00:00Z", "Microsoft earnings surge on higher Azure revenues"),
        ("invalid", "MSFT", "2024-02-30", "Microsoft raises guidance for its cloud division"),
        ("unsupported", "FAKE", "2024-01-08", "Microsoft reports weaker earnings for the quarter"),
        ("ambiguous", "MSFT", "2024-01-08", "Microsoft and NVIDIA increase investment in cloud computing"),
    ]
    path = tmp_path / "evidence.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("external_id", "ticker", "published_at", "headline", "source_url",
                         "publisher", "dataset_name", "dataset_url"))
        for external_id, ticker, published, headline in rows:
            writer.writerow((external_id, ticker, published, headline, f"https://example.test/{external_id}",
                             "Original publisher", "Fixture dataset", "https://example.test/dataset"))
    return path


WINDOW = {"analysis_mode": "historical", "as_of_date": "2024-01-10", "lookback_days": 3}


def test_import_and_temporal_isolation(tmp_path, monkeypatch):
    app, _ = make_app(tmp_path, monkeypatch, [])
    file = sample_file(tmp_path)
    assert import_file(file, app.state.settings, dry_run=True)["valid"] == 4
    assert not app.state.settings.database_path.exists()
    assert import_file(file, app.state.settings) == {"valid": 4, "rejected": 3, "inserted": 4, "duplicates": 0}
    assert import_file(file, app.state.settings)["duplicates"] == 4

    with TestClient(app) as client:
        seed(app, "Microsoft raises sales forecast after strong demand", "day-only")
        assert client.get("/api/news/MSFT").json()["total"] == 1
        assert client.get("/api/sentiment/MSFT/documents").json()["total"] == 1
        records = client.get("/api/sentiment/MSFT/documents", params=WINDOW).json()["documents"]
        by_id = {item["document"]["historical"]["external_id"]: item["document"] for item in records}
        assert set(by_id) == {"day-only", "timestamp"}
        assert by_id["day-only"]["published_at"] is None
        assert by_id["day-only"]["historical"]["publication_date"] == "2024-01-08"
        assert by_id["timestamp"]["published_at"].startswith("2024-01-10T23:30")
        assert by_id["timestamp"]["publisher"] == "Original publisher"

        response = client.post("/api/agent/run/MSFT", params={**WINDOW, "collection_mode": "automatic"})
        assert response.status_code == 200, response.text
        run = response.json()
        assert run["request"]["collection_mode"] == "cached_only"
        assert run["status"] == "insufficient_data" and run["collection_rounds"] == []
        assert run["evidence_quality"]["enabled_collection_sources"] == []
        assert run["evidence_quality"]["scored_documents"] == 2
        assert run["evidence_quality"]["scored_without_publication_date"] == 0
        assert run["evidence"]["period_start"].startswith("2024-01-08T00:00")
        assert run["evidence"]["period_end"].startswith("2024-01-10T23:59:59.999999")
        assert {item["source"] for item in run["evidence"]["documents"]} == {"historical_dataset"}
        live = client.post("/api/agent/run/MSFT").json()
        assert live["analysis_mode"] == "live" and live["evidence_quality"]["scored_documents"] == 1
        assert live["evidence"]["documents"][0]["source"] == "gdelt"
        assert client.get("/api/agent/runs", params=WINDOW).json()["total"] == 1

        for date in ("", "bad", (datetime.now(UTC) + timedelta(days=1)).date().isoformat()):
            invalid = {**WINDOW, "as_of_date": date}
            assert client.post("/api/agent/run/MSFT", params=invalid).status_code == 422
            assert client.get("/api/sentiment/MSFT", params=invalid).status_code == 422
        assert client.post("/api/agent/run/MSFT", params={**WINDOW, "refresh": True}).status_code == 422
        empty = client.post("/api/agent/run/MSFT", params={**WINDOW, "as_of_date": "2023-01-10",
                                                          "synthesize": True}).json()
        assert empty["report"]["generation_status"] == "skipped"
        assert empty["collection_rounds"] == []


def test_historical_report_prompt_provenance_and_cache(tmp_path, monkeypatch):
    app, calls = make_app(tmp_path, monkeypatch, [reply(english_draft()), reply(english_draft())])
    import_file(sample_file(tmp_path), app.state.settings)
    with TestClient(app) as client:
        reports = []
        for days in (3, 4):
            run = client.post("/api/agent/run/MSFT", params={**WINDOW, "lookback_days": days}).json()
            path = f"/api/reports/generate/{run['run_id']}"
            response = client.post(path)
            assert response.status_code == 200, response.text
            report = response.json()
            assert report["validation_status"] == "passed"
            assert report["analysis_mode"] == "historical" and report["as_of_date"] == "2024-01-10"
            assert report["datasets"] == ["Fixture dataset"]
            assert report["citations"]["D1"]["url"] == "https://example.test/timestamp"
            assert report["citations"]["D1"]["historical"]["dataset_url"] == "https://example.test/dataset"
            assert client.post(path).json()["report_id"] == report["report_id"]
            assert client.get("/api/reports", params={**WINDOW, "lookback_days": days}).json()["total"] == 1
            body = json.loads(calls[-1]["messages"][1]["content"])
            assert body["historical_window"]["reference_date"] == "2024-01-10"
            assert "Exclude later events" in calls[-1]["messages"][0]["content"]
            reports.append(report)
        assert len(calls) == 2
        assert reports[0]["input_hash"] != reports[1]["input_hash"]
