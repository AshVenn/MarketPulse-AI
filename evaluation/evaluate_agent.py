"""Run five predefined routing scenarios through the production FastAPI graph."""

import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import delete

from backend.app.main import create_app
from backend.app.sentiment_repository import attempts

from .common import OUTPUT, RESULTS, RUN, SOURCE, backup, evaluation_settings, write_csv, write_json

BASE_ROUTE = ["inspect_data", "aggregate", "assess_evidence", "prepare_evidence"]
REPAIR_ROUTE = ["generate_synthesis", "validate_synthesis", "repair_synthesis",
                "validate_synthesis", "finalize_report"]


def no_network(request):
    raise AssertionError(f"Unexpected request: {request.method} {request.url.host}{request.url.path}")


def request_json(client, method, endpoint, **kwargs):
    start = perf_counter()
    response = client.request(method, endpoint, **kwargs)
    seconds = perf_counter() - start
    response.raise_for_status()
    return response.json(), seconds


def get_frozen(client):
    return request_json(client, "GET", f"/api/agent/runs/{RUN}")[0]


def run_agent(client, ticker="MSFT", **params):
    return request_json(client, "POST", f"/api/agent/run/{ticker}", params={"lookback_days": 45, **params})


def remove_predictions(engine, document_ids):
    with engine.begin() as connection:
        connection.execute(delete(attempts).where(attempts.c.document_id.in_(document_ids)))


def observe_model(app):
    score_calls = []
    model = app.state.sentiment.model
    original = model.predict

    def predict(batch):
        score_calls.append(len(batch))
        return original(batch)

    model.predict = predict
    return score_calls


def scenario_row(name, designation, conditions, evidence, seconds, expected, checks,
                 score_batches, llm_calls, requests, report=None):
    trace = [*evidence["trace"], *(report["trace"] if report else [])]
    nodes = [entry["node"] for entry in trace]
    new_scores = sum(entry["output_counts"].get("new_scores", 0) for entry in evidence["trace"])
    return {
        "scenario": name, "designation": designation, "input_conditions": conditions,
        "expected_route": " -> ".join(expected), "actual_nodes": " -> ".join(nodes),
        "decisions": " -> ".join(entry["decision"] for entry in trace),
        "collection_rounds": len(evidence["collection_rounds"]), "source_http_requests": requests,
        "reused_predictions": evidence["evidence_quality"]["scored_documents"] - new_scores,
        "new_predictions": new_scores, "scoring_batch_calls": len(score_batches), "llm_calls": llm_calls,
        "evidence_status": evidence["status"], "generation_status": report["generation_status"] if report else "not_requested",
        "terminated": True, "seconds": seconds, "passed": nodes == expected and all(checks.values()),
    }, {"checks": checks, "trace": trace, "run": evidence, "report": report,
        "scoring_batch_sizes": score_batches}


def main():
    settings = evaluation_settings()
    rows, details = [], {}

    def record(*args, **kwargs):
        row, detail = scenario_row(*args, **kwargs)
        rows.append(row)
        details[row["scenario"]] = detail
        print(f"{row['scenario']}: {row['passed']} ({row['evidence_status']})", flush=True)

    source_calls, llm_calls = Counter(), Counter()

    def source_response(request):
        source_calls[request.url.host] += 1
        if request.url.host == "api.gdeltproject.org":
            return httpx.Response(429, headers={"Retry-After": "120"})
        if request.url.host == "data.sec.gov":
            return httpx.Response(200, json={"cik": "0000789019", "name": "Microsoft Corporation",
                                             "filings": {"recent": {
                "form": [], "accessionNumber": [], "acceptanceDateTime": [],
            }}})
        return no_network(request)

    def invalid_ollama(request):
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": settings.ollama_model, "digest": "controlled-fixture"}]})
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "controlled-fixture"})
        if request.url.path == "/api/chat":
            llm_calls["chat"] += 1
            content = {"executive_summary": "The reports show a revenue change of 90%.",
                       "key_findings": [{"text": "The reports mention spending.", "citations": ["D99"]}],
                       "sentiment_drivers": [], "risk_factors": [], "limitations": [], "citations": ["D99"]}
            return httpx.Response(200, json={"model": settings.ollama_model, "done": True, "done_reason": "stop",
                                             "message": {"content": json.dumps(content) if llm_calls["chat"] == 1 else "{"}})
        return no_network(request)

    # Keep fixture writes and removed predictions out of the shared evaluation database.
    with TemporaryDirectory(dir=OUTPUT) as directory:
        path = Path(directory) / "scenarios.sqlite3"
        backup(SOURCE, path)
        fixture = settings.model_copy(update={"database_path": path})
        deny = httpx.MockTransport(no_network)
        with TestClient(create_app(fixture, http_transport=deny, ollama_transport=deny)) as client:
            frozen = get_frozen(client)
            expected_ids = {doc["document_id"] for doc in frozen["evidence"]["documents"] if doc["prediction"]}
            assert len(expected_ids) == 5
            batches = observe_model(client.app)
            evidence, seconds = run_agent(client)
            record("1. Existing predictions", "Real local execution", "Historical Microsoft, cached-only",
                   evidence, seconds, BASE_ROUTE, {
                       "reused_five": evidence["evidence_quality"]["scored_documents"] == 5 and not batches,
                       "same_scored_evidence": {doc["document_id"] for doc in evidence["evidence"]["documents"]
                                                if doc["prediction"]} == expected_ids,
                       "insufficient_warning": evidence["status"] == "insufficient_data" and bool(evidence["warnings"]),
                       "no_collection": not evidence["collection_rounds"],
                       "stored_route": evidence["trace"][0]["decision"] == "use_stored",
                   }, list(batches), 0, 0)

            evidence, seconds = run_agent(client, ticker="TSLA", synthesize=True, language="en")
            report = evidence.pop("report")
            empty_result = (evidence, seconds, report)

        with TestClient(create_app(fixture, http_transport=httpx.MockTransport(source_response),
                                   ollama_transport=httpx.MockTransport(invalid_ollama))) as client:
            batches = observe_model(client.app)
            # First run reaches GDELT. The second probes cooldown through the same production client.
            evidence, seconds = run_agent(client, collection_mode="automatic")
            first_requests = dict(source_calls)
            follow, _ = run_agent(client, collection_mode="automatic")
            limited_checks = {
                "one_initial_round": len(evidence["collection_rounds"]) == len(follow["collection_rounds"]) == 1,
                "one_gdelt_http_request_across_both_runs": source_calls["api.gdeltproject.org"] == 1,
                "both_runs_record_429_and_cooldown": all(
                    any(issue["http_status"] == 429 and issue["retry_after_seconds"] > 0
                        for issue in result["source_failures"]) for result in (evidence, follow)),
                "retained_five_scores_and_warned": evidence["evidence_quality"]["scored_documents"] == 5
                and any("gdelt" in warning.lower() for warning in evidence["warnings"]),
            }
            limited = (evidence, seconds, limited_checks, list(batches), first_requests, follow, dict(source_calls))

            report, seconds = request_json(client, "POST", f"/api/reports/generate/{RUN}",
                                           params={"language": "en", "regenerate": True})
            unchanged = get_frozen(client) == frozen
            saved = request_json(client, "GET", f"/api/reports/{report['report_id']}")[0]
            invalid = (report, seconds, unchanged, saved == report, llm_calls["chat"])

        with TestClient(create_app(fixture, http_transport=deny, ollama_transport=deny)) as client:
            remove_predictions(client.app.state.database, expected_ids)
            batches = observe_model(client.app)
            evidence, seconds = run_agent(client)
            record("2. Missing predictions", "Real CPU inference on isolated copy",
                   "Same five historical headlines, prediction rows removed from the copy", evidence, seconds,
                   ["inspect_data", "analyze_sentiment", *BASE_ROUTE[1:]], {
                       "fresh_scores": sum(batches) == evidence["evidence_quality"]["scored_documents"] == 5,
                       "scoring_route": evidence["trace"][0]["decision"] == "score_missing",
                       "no_collection": not evidence["collection_rounds"],
                   }, list(batches), 0, 0)

    evidence, seconds, report = empty_result
    record("3. Empty evidence", "Real local execution", "Historical Tesla storage, cached-only with synthesis",
           evidence, seconds, [*BASE_ROUTE, "generate_synthesis", "finalize_report"], {
               "nothing_scored": evidence["evidence_quality"]["scored_documents"] == 0,
               "skipped": report["generation_status"] == "skipped" and report["validation_status"] == "not_run",
               "no_attempts": not report["attempt_metrics"] and not evidence["collection_rounds"],
           }, [], 0, 0, report)

    evidence, seconds, checks, batches, first_requests, follow, all_requests = limited
    record("4. GDELT rate limit", "Simulated HTTP 429", "Historical Microsoft with automatic collection",
           evidence, seconds, ["inspect_data", "collect", *BASE_ROUTE], checks, batches, 0, sum(first_requests.values()))
    details[rows[-1]["scenario"]].update(cooldown_probe=follow, requests_first_run=first_requests,
                                         requests_both_runs=all_requests)

    report, seconds, unchanged, saved, calls = invalid
    # Only the synthesis route runs here. Keep the frozen run separately in the trace artifact.
    synthesis_input = {**frozen, "trace": [], "collection_rounds": []}
    record("5. Invalid draft", "Simulated Ollama chat", "Frozen Microsoft evidence; unknown citation then invalid JSON",
           synthesis_input, seconds, REPAIR_ROUTE, {
               "two_calls": calls == 2, "saved_failure": saved and report["validation_status"] == "failed"
               and report["generation_status"] == "failed" and report["synthesis"] is None,
               "saved_evidence_unchanged": unchanged,
               "recorded_expected_errors": report["validation_errors"] == [
                   "Missing or unknown citation identifier", "Invalid synthesis JSON",
               ],
           }, [], calls, 0, report)
    details[rows[-1]["scenario"]]["frozen_run"] = frozen
    write_csv(RESULTS / "agent_scenarios.csv", rows)
    write_json(RESULTS / "agent_traces.json", details)
    if not all(row["passed"] for row in rows):
        raise SystemExit("At least one route differed from the predefined expectations. See the saved traces.")


if __name__ == "__main__":
    main()
