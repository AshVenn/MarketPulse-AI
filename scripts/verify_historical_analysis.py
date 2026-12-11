"""Verify the imported snapshot on an isolated SQLite backup."""

import argparse
from contextlib import closing
from time import perf_counter

import httpx
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app
from evaluation.common import DATABASE, REPORT, ROOT, backup, readonly, write_json
from evaluation.verify_evidence import TABLES
from .import_historical_news import import_file
from .prepare_historical_news import LOOKBACK, REFERENCE_DATE

OUTPUT = ROOT / "data/phase7-3-verification"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthesize", action="store_true", help="Make one local report request for NVDA")
    args = parser.parse_args()
    path = OUTPUT / "historical.sqlite3"
    if path.exists():
        raise SystemExit("Archive the existing verification database before repeating this demonstration.")
    backup(DATABASE, path)
    settings = Settings(database_path=path)
    report = {"imports": [], "runs": {}}
    for _ in range(2):
        start = perf_counter()
        result = import_file(ROOT / "data/historical/financial_news.csv", settings)
        report["imports"].append({**result, "seconds": perf_counter() - start})
    assert report["imports"][0]["inserted"] and report["imports"][1]["inserted"] == 0

    collection_requests = []

    def reject_collection(request):
        collection_requests.append(str(request.url))
        raise AssertionError("Historical execution attempted external collection.")

    with TestClient(create_app(settings, http_transport=httpx.MockTransport(reject_collection))) as client:
        preserved = client.get(f"/api/reports/{REPORT}")
        preserved.raise_for_status()
        assert preserved.json()["validation_status"] == "passed"
        sample = {"analysis_mode": "historical", "as_of_date": str(REFERENCE_DATE), "lookback_days": LOOKBACK,
                  "max_documents": 50, "collection_mode": "cached_only"}
        for ticker in ("NVDA", "MSFT", "AAPL", "TSLA", "AMZN", "NVDA-empty", "NVDA-reuse"):
            params = dict(sample)
            if ticker.endswith("-empty"):
                params["as_of_date"] = "2025-12-06"
            params["synthesize"] = args.synthesize and ticker == "NVDA"
            start = perf_counter()
            response = client.post(f"/api/agent/run/{ticker.split('-')[0]}", params=params)
            response.raise_for_status()
            data = response.json()
            assert data["collection_rounds"] == [] and data["analysis_mode"] == "historical"
            report["runs"][ticker] = {"seconds": perf_counter() - start, "response": data}
            print(ticker, data["status"], data["evidence_quality"]["scored_documents"],
                  data.get("report", {}).get("generation_status"), flush=True)
            write_json(OUTPUT / "demonstration.json", report)
        assert client.get(f"/api/reports/{REPORT}").json() == preserved.json()
    assert not collection_requests
    report["external_collection_requests"] = len(collection_requests)

    with closing(readonly(DATABASE)) as source, closing(readonly(path)) as copy:
        report["integrity"] = copy.execute("PRAGMA integrity_check").fetchone()[0]
        report["foreign_key_violations"] = len(copy.execute("PRAGMA foreign_key_check").fetchall())
        report["preserved_rows"] = {}
        for table in TABLES:
            original = set(source.execute(f"SELECT * FROM {table}"))
            assert original <= set(copy.execute(f"SELECT * FROM {table}"))
            report["preserved_rows"][table] = len(original)
        assert report["integrity"] == "ok" and report["foreign_key_violations"] == 0
    write_json(OUTPUT / "demonstration.json", report)


if __name__ == "__main__":
    main()
