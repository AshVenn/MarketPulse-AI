"""Compare the same local API operations with and without result reuse."""

from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

import httpx
from fastapi.testclient import TestClient

from backend.app.main import create_app

from .common import OUTPUT, RESULTS, SOURCE, backup, evaluation_settings, read_json, write_csv, write_json
from .evaluate_agent import get_frozen, no_network, observe_model, remove_predictions, request_json
from .evaluate_synthesis import RAW_OUTPUT, generate


def finbert_rows(settings):
    rows = []
    with TemporaryDirectory(dir=OUTPUT) as directory:
        path = Path(directory) / "finbert-timing.sqlite3"
        backup(SOURCE, path)
        fixture = settings.model_copy(update={"database_path": path})
        deny = httpx.MockTransport(no_network)
        with TestClient(create_app(fixture, http_transport=deny, ollama_transport=deny)) as client:
            app = client.app
            run = get_frozen(client)
            ids = {doc["document_id"] for doc in run["evidence"]["documents"] if doc["prediction"]}
            available = app.state.sentiment.records("MSFT", None, None)
            assert {r.document.id for r in available if r.status != "context_only"} == ids
            app.state.sentiment.model.predict([(r.document.id, r.document.sentiment_text)
                                               for r in available if r.document.id in ids])
            calls = observe_model(app)
            for repeat in range(1, 4):
                remove_predictions(app.state.database, ids)
                for condition in ("new", "cached"):
                    calls.clear()
                    result, seconds = request_json(client, "POST", "/api/analyze/MSFT")
                    new = len(result["predictions"])
                    reused = result["skipped_cached"]
                    assert not result["failures"] and new + reused == len(ids)
                    assert sum(calls) == new == (len(ids) if condition == "new" else 0)
                    rows.append({"component": "FinBERT", "condition": condition, "repeat": repeat,
                                 "seconds": seconds, "status": "ok", "eligible_documents": len(ids),
                                 "new_predictions": new, "reused_predictions": reused,
                                 "scoring_batch_calls": len(calls), "llm_calls": "", "report_id": "",
                                 "same_report_reused": "", "input_hash": ""})
    return rows


def qwen_rows(settings):
    records = read_json(RAW_OUTPUT)["records"]
    rows = []
    accepted_ids = set()
    for record in records:
        report = record["report"]
        if report["validation_status"] == "passed":
            accepted_ids.add(report["report_id"])
        rows.append({"component": "Qwen3", "condition": "new", "repeat": record["experiment_id"],
                     "seconds": record["seconds"], "status": report["generation_status"], "eligible_documents": "",
                     "new_predictions": "", "reused_predictions": "", "scoring_batch_calls": "",
                     "llm_calls": len(record["attempts"]), "report_id": report["report_id"],
                     "same_report_reused": False, "input_hash": report["input_hash"]})

    with TestClient(create_app(settings, http_transport=httpx.MockTransport(no_network))) as client:
        async def forbid_chat(*args):
            raise RuntimeError("Cache key miss. No extra Qwen3 calls are allowed in the cache benchmark.")

        client.app.state.ollama.chat = forbid_chat
        for repeat in range(1, 4):
            report, seconds = generate(client, regenerate=False)
            assert report["validation_status"] == "passed"
            rows.append({"component": "Qwen3", "condition": "cached", "repeat": repeat, "seconds": seconds,
                         "status": "ok", "eligible_documents": "", "new_predictions": "", "reused_predictions": "",
                         "scoring_batch_calls": "", "llm_calls": 0, "report_id": report["report_id"],
                         "same_report_reused": report["report_id"] in accepted_ids,
                         "input_hash": report["input_hash"]})
    return rows


def describe(values):
    if not values:
        return {"n": 0}
    return {"n": len(values), "mean": mean(values), "median": median(values),
            "minimum": min(values), "maximum": max(values)}


def compare(rows, component):
    new = [r for r in rows if r["component"] == component and r["condition"] == "new"]
    cached = [r for r in rows if r["component"] == component and r["condition"] == "cached"]
    hashes = {r["input_hash"] for r in cached}
    successes = [r["seconds"] for r in new if r["status"] in {"ok", "generated"} and r["input_hash"] in hashes]
    misses = [r["seconds"] for r in new if r["status"] not in {"ok", "generated"}]
    result = {"new": describe(successes), "cached": describe([r["seconds"] for r in cached]),
              "failed_or_unavailable_new": describe(misses)}
    if successes and cached:
        before = result["new"]["median"]
        after = result["cached"]["median"]
        result.update(median_speedup=before / after, median_time_reduction_pct=100 * (before - after) / before)
    return result


def main():
    settings = evaluation_settings()
    rows = finbert_rows(settings) + qwen_rows(settings)
    write_csv(RESULTS / "cache_benchmarks.csv", rows)
    metrics = {component: compare(rows, component) for component in ("FinBERT", "Qwen3")}
    write_json(RESULTS / "cache_metrics.json", metrics)
    print(metrics)


if __name__ == "__main__":
    main()
