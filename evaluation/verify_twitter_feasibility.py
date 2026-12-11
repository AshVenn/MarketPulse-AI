"""Local, network-free Phase 7.1 verification."""

from __future__ import annotations

import ast
import json
import logging
from contextlib import closing
from datetime import datetime
from subprocess import check_output
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
from dateutil.parser import parse
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app
from .common import DATABASE, REPORT, ROOT, RUN, SOURCE, backup, readonly, write_json
from .verify_evidence import TABLES

OUTPUT = ROOT / "data/phase7-1-verification"
UPSTREAM = OUTPUT / "upstream/twitter_scraper_selenium"
AUDITED_REVISION = "62580cfb0359db4f6000e35afc796140a9445950"


def load_definition(filename, name, context, class_name=None):
    source = UPSTREAM / filename
    nodes = ast.parse(source.read_text(encoding="utf-8")).body
    if class_name:
        nodes = next(node.body for node in nodes if isinstance(node, ast.ClassDef) and node.name == class_name)
    definition = next(node for node in nodes if isinstance(node, ast.FunctionDef) and node.name == name)
    module = ast.Module(body=[definition], type_ignores=[])
    exec(compile(module, str(source), "exec"), context)
    return context[name]


def offline_profile():
    revision = check_output(["git", "-C", str(UPSTREAM.parent), "rev-parse", "HEAD"], text=True).strip()
    if revision != AUDITED_REVISION:
        raise RuntimeError(f"Check out the audited scraper revision {AUDITED_REVISION} first.")
    started = perf_counter()
    logger = Mock(spec=logging.Logger)
    timestamp = load_definition("element_finder.py", "find_timestamp",
                                {"parse": parse, "By": SimpleNamespace(TAG_NAME="tag"), "logger": logger}, "Finder")
    value = "2021-08-26T17:02:38Z"
    element = Mock()
    element.find_element.return_value.get_attribute.return_value = value
    parsed = timestamp(element)
    assert datetime.fromisoformat(parsed).isoformat() == "2021-08-26T17:02:38+00:00"
    element.find_element.assert_called_once_with("tag", "time")
    element.find_element.return_value.get_attribute.assert_called_once_with("datetime")
    for invalid in (None, "not a timestamp"):
        element.find_element.return_value.get_attribute.return_value = invalid
        assert timestamp(element) is None
    assert timestamp(Mock(**{"find_element.side_effect": LookupError("missing time")})) is None
    wrapped = load_definition("profile.py", "scrape_profile", {
        "Profile": Mock(), "os": SimpleNamespace(getcwd=lambda: "/fixture"), "json": json,
    })
    row = {"1": {"tweet_id": "1", "username": "fixture", "posted_time": parsed,
                 "tweet_url": "https://example.test/fixture/status/1", "content": "Local fixture text"}}
    results = (row, {}, None)
    for result in results:
        wrapped.__globals__["Profile"].return_value.scrap.return_value = result
        output = wrapped("fixture", browser="chrome", tweets_count=5, headless=True)
        assert isinstance(output, str) and json.loads(output) == result
    return {"designation": "offline fixture only", "audited_revision": revision, "parsed_timestamp_fixture": parsed,
            "missing_and_invalid_return": None, "wrapper_json_strings": ["object", "{}", "null"],
            "duration_seconds": perf_counter() - started}


def unavailable(request):
    raise AssertionError(f"Unexpected outbound request: {request.method} {request.url.host}")


def database_checks(path):
    with closing(readonly(path)) as db:
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        violations = len(db.execute("PRAGMA foreign_key_check").fetchall())
    assert integrity == "ok" and not violations
    return {"integrity": integrity, "foreign_key_violations": violations}


def verify():
    profile = offline_profile()
    destination = OUTPUT / "sources.sqlite3"
    backup(DATABASE, destination)
    settings = Settings(database_path=destination)
    deny = httpx.MockTransport(unavailable)
    with TestClient(create_app(settings, http_transport=deny, ollama_transport=deny)) as client:
        client.app.state.sentiment.model.predict = Mock(side_effect=AssertionError("Unexpected FinBERT inference"))
        historical = client.get(f"/api/agent/runs/{RUN}")
        report = client.get(f"/api/reports/{REPORT}")
        historical.raise_for_status()
        report.raise_for_status()
        saved = report.json()
        assert saved["run_id"] == str(RUN) and saved["language"] == "en"
        assert saved["validation_status"] == "passed"
        started = perf_counter()
        response = client.post("/api/agent/run/MSFT", params={"lookback_days": 14, "collection_mode": "cached_only"})
        seconds = perf_counter() - started
        response.raise_for_status()
        result = response.json()
        assert not result["collection_rounds"]
        client.app.state.sentiment.model.predict.assert_not_called()
        assert set(result["evidence_quality"]["enabled_collection_sources"]) == {"gdelt", "sec_edgar"}
        sec = client.get("/api/sentiment/MSFT/documents", params={"source": "sec_edgar", "limit": 100})
        sec.raise_for_status()
        sec_documents = sec.json()["documents"]
        assert sec_documents and all(row["status"] == "context_only" and row["prediction"] is None
                                     for row in sec_documents)
        assert client.get(f"/api/reports/{REPORT}").json() == saved
    with closing(readonly(DATABASE)) as original, closing(readonly(destination)) as copy:
        counts = {}
        for table in TABLES:
            old_rows = set(original.execute(f"SELECT * FROM {table}"))
            new_rows = set(copy.execute(f"SELECT * FROM {table}"))
            assert old_rows <= new_rows
            counts[table] = {"preserved": len(old_rows), "copy_total": len(new_rows)}
    return {
        "profile_feasibility": profile,
        "live_collection": {"status": "authorization_unavailable", "requests": 0, "profiles_enabled": []},
        "cached_microsoft": {"duration_seconds": seconds, "result": result},
        "historical_run_id": str(RUN), "historical_report_id": str(REPORT), "historical_rows": counts,
        "sqlite": {path.name: database_checks(path) for path in (SOURCE, DATABASE, destination)},
        "sec_context_only_documents_checked": len(sec_documents),
    }


if __name__ == "__main__":
    verification = verify()
    write_json(OUTPUT / "feasibility.json", verification)
    cached = verification["cached_microsoft"]["result"]
    print(verification["profile_feasibility"])
    print(cached["status"], cached["evidence_quality"])
    print(verification["historical_rows"])
    print(verification["sqlite"])
