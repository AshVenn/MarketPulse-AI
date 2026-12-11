"""Measure five real report generations and preserve every Ollama draft."""

import argparse
import csv
import json
import re
from collections import Counter
from copy import deepcopy
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from fastapi.testclient import TestClient

from backend.app.agents.repository import get_run
from backend.app.agents.schemas import AgentRun
from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.report_repository import get_report
from backend.app.services.synthesis import (
    CLAIM_LIMITS, WRITTEN_NUMBERS, build_prompt, mandatory_limitations,
    original_limitations, synthesis_format, validate_synthesis, verified_statistics,
)

from .common import REPORT, RESULTS, RUN, evaluation_settings, read_json, write_csv, write_json

JUDGMENTS = ("Supported", "Partially supported", "Unsupported", "Contradicted", "Not assessable")
ENDPOINT = f"/api/reports/generate/{RUN}"
WORKSHEET = RESULTS / "claim_annotation.csv"
RAW_OUTPUT = RESULTS / "synthesis_raw_outputs.json"


def parse_draft(attempt):
    message = attempt.get("response", {}).get("message", {})
    try:
        return json.loads(message.get("content", ""))
    except (ValueError, TypeError):
        return None


def claims_in(draft, section):
    claims = draft.get(section)
    if not isinstance(claims, list):
        return []
    return [claim for claim in claims if isinstance(claim, dict)]


def generate(client, *, regenerate):
    started = perf_counter()
    response = client.post(ENDPOINT, params={"language": "en", "regenerate": regenerate})
    duration = perf_counter() - started
    response.raise_for_status()
    return response.json(), duration


def draft_checks(attempt, allowed):
    message = attempt.get("response", {}).get("message", {})
    try:
        draft = json.loads(message.get("content", ""))
    except (ValueError, TypeError):
        return {"valid_json": False, "citation_ids": [], "prose_without_numbers": None}
    if not isinstance(draft, dict):
        return {"valid_json": True, "citation_ids": [], "prose_without_numbers": None}
    claims = [c for section in CLAIM_LIMITS for c in claims_in(draft, section)]
    references = [ref for c in [draft, *claims] if isinstance(c.get("citations"), list) for ref in c["citations"]]
    limitations = draft.get("limitations")
    prose = [draft.get("executive_summary"), *[c.get("text") for c in claims],
             *(limitations if isinstance(limitations, list) else [])]
    texts = [p for p in prose if isinstance(p, str)]
    return {
        "valid_json": True,
        "citation_ids": [{"id": ref, "valid": isinstance(ref, str) and ref in allowed} for ref in references],
        "prose_without_numbers": all(not (re.search(r"\d|[%€$]", p) or WRITTEN_NUMBERS.search(p))
                                     for p in texts) if texts else None,
    }


def rate(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "rate": numerator / denominator if denominator else None}


def write_worksheet(records, allowed, statistics):
    # Use each accepted report or the latest parseable rejected draft for that experiment.
    queues = []
    for record in records:
        draft = record["report"]["synthesis"]
        origin = "Accepted report"
        if draft is None:
            for index, attempt in reversed(list(enumerate(record["attempts"], 1))):
                draft = parse_draft(attempt)
                if isinstance(draft, dict) and any(claims_in(draft, section) for section in CLAIM_LIMITS):
                    origin = f"Rejected draft, attempt {index}"
                    break
        if isinstance(draft, dict):
            queues.append([(record, origin, section, claim) for section in CLAIM_LIMITS
                           for claim in claims_in(draft, section)
                           if isinstance(claim.get("text"), str) and claim["text"].strip()])
    selected = [queue[index] for index in range(max(map(len, queues), default=0))
                for queue in queues if index < len(queue)][:15]
    fields = ("experiment_id", "report_id", "output_origin", "section", "claim", "citation_ids", "headlines",
              "source_urls", "verified_statistics", "human_judgment", "annotation_comments")
    rows = []
    for record, origin, section, claim in selected:
        refs = claim.get("citations")
        refs = [ref for ref in refs if isinstance(ref, str)] if isinstance(refs, list) else []
        rows.append(dict(zip(fields, (
            record["experiment_id"], record["report"]["report_id"], origin, section, claim["text"],
            json.dumps(refs), json.dumps({ref: allowed[ref].title if ref in allowed else None for ref in refs},
                                        ensure_ascii=False),
            json.dumps({ref: allowed[ref].url if ref in allowed else None for ref in refs}),
            json.dumps(statistics), "", "",
        ), strict=True)))
    write_csv(WORKSHEET, rows, fields)
    return len(rows)


def annotate(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    counts = Counter(row["human_judgment"].strip() for row in rows)
    invalid = set(counts) - {"", *JUDGMENTS}
    if invalid:
        raise ValueError(f"Unknown judgments: {sorted(invalid)}")
    reviewed = len(rows) - counts[""]
    groups = {}
    for origin in ("Accepted report", "Rejected draft"):
        group = [row["human_judgment"].strip() for row in rows if row["output_origin"].startswith(origin)]
        completed = sum(bool(item) for item in group)
        groups[origin] = {"total": len(group), "reviewed": completed,
                          "rates_among_reviewed": {label: rate(group.count(label), completed) for label in JUDGMENTS}}
    return {"status": "complete" if reviewed and reviewed == len(rows) else "pending",
            "reviewed": reviewed, "total": len(rows),
            "rates_among_reviewed": {label: rate(counts[label], reviewed) for label in JUDGMENTS},
            "by_output_origin": groups}


def verify_safeguards(records, allowed, model):
    # Mutate an accepted response in memory. These deterministic probes make no Ollama calls.
    accepted = next((record for record in records if record["report"]["validation_status"] == "passed"), None)
    if accepted is None:
        return {"status": "unavailable", "reason": "No accepted response was available to mutate."}
    original = accepted["attempts"][-1]["response"]
    base = json.loads(original["message"]["content"])
    missing = {key: value for key, value in base.items() if key != "executive_summary"}
    probes = {
        "unknown_citation": (json.dumps({**base, "citations": ["D999"]}), "stop", "citation identifier"),
        "numerical_prose": (json.dumps({**base, "executive_summary": "The revenue increased by 90%."}),
                            "stop", "Numerical claims"),
        "missing_field": (json.dumps(missing), "stop", "missing synthesis fields"),
        "invalid_json": ("{", "stop", "Invalid synthesis JSON"),
        "truncated_output": ("{", "length", "truncated"),
    }
    results = {}
    for name, (content, reason, expected) in probes.items():
        response = deepcopy(original)
        response["done_reason"] = reason
        response["message"]["content"] = content
        try:
            validate_synthesis(response, allowed, model, "en")
        except ValueError as error:
            results[name] = {"passed": expected in str(error), "observed": str(error)}
        else:
            results[name] = {"passed": False, "observed": "Unexpected acceptance"}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--annotations", action="store_true", help="Summarize saved human judgments only")
    modes.add_argument("--prepare-worksheet", action="store_true", help="Use saved drafts without model calls")
    parser.add_argument("--worksheet", type=Path, default=WORKSHEET,
                        help="Worksheet to summarize with --annotations")
    args = parser.parse_args()
    if args.annotations:
        metrics = annotate(args.worksheet)
        write_json(RESULTS / "claim_annotation_metrics.json", metrics)
        print(json.dumps(metrics))
        return
    if WORKSHEET.exists() and annotate(WORKSHEET)["reviewed"]:
        raise SystemExit("Back up the reviewed worksheet before rerunning generation.")
    if args.prepare_worksheet:
        saved = read_json(RAW_OUTPUT)
        configuration = saved["configuration"]
        run = AgentRun.model_validate(configuration["frozen_run"])
        settings = Settings(ollama_num_ctx=configuration["num_ctx"], ollama_num_predict=configuration["num_predict"])
        _, allowed = build_prompt(run, "en", settings)
        metrics_path = RESULTS / "synthesis_metrics.json"
        metrics = read_json(metrics_path)
        metrics["worksheet_claims"] = write_worksheet(saved["records"], allowed, verified_statistics(run))
        metrics["controlled_safeguards"] = verify_safeguards(saved["records"], allowed, configuration["model"])
        write_json(metrics_path, metrics)
        print(f"Prepared {metrics['worksheet_claims']} claims for human review.")
        return

    settings = evaluation_settings()
    if settings.ollama_model != "qwen3:4b-instruct":
        raise SystemExit("Set the production model to the installed qwen3:4b-instruct before this experiment.")
    records = []
    with TestClient(create_app(settings)) as client:
        app = client.app.state
        run = get_run(app.database, RUN)
        historical = get_report(app.database, REPORT)
        if not run or not historical or historical.run_id != RUN or historical.validation_status != "passed":
            raise RuntimeError("The frozen Microsoft run or validated English report is missing.")
        assert (run.ticker, historical.language) == ("MSFT", "en")
        messages, allowed = build_prompt(run, "en", settings)
        statistics = verified_statistics(run)
        configuration = {
            "model": settings.ollama_model, "base_url": settings.ollama_base_url,
            "temperature": settings.ollama_temperature, "num_ctx": settings.ollama_num_ctx,
            "num_predict": settings.ollama_num_predict, "language": "en", "think": False,
            "messages": messages, "format": synthesis_format("en", allowed),
            "frozen_run": run.model_dump(mode="json"), "historical_report_id": str(REPORT),
        }
        original_chat = app.ollama.chat
        attempts = []

        async def record_chat(messages, output_format):
            entry = {"messages": messages}
            attempts.append(entry)
            try:
                entry["response"] = await original_chat(messages, output_format)
            except Exception as error:
                entry["error"] = str(error)
                raise
            return entry["response"]

        app.ollama.chat = record_chat
        for index in range(1, 6):
            attempts = []
            report, seconds = generate(client, regenerate=True)
            for attempt in attempts:
                attempt["checks"] = draft_checks(attempt, allowed)
            records.append({"experiment_id": index, "seconds": seconds, "attempts": attempts, "report": report})
            write_json(RAW_OUTPUT, {"configuration": configuration, "records": records})
            print(f"Experiment {index}: {report['generation_status']}, {len(attempts)} calls", flush=True)

    rows = []
    for record in records:
        report, attempts = record["report"], record["attempts"]
        accepted = report["validation_status"] == "passed"
        matches = [
            ref in allowed and entry["url"] == allowed[ref].url
            and urlsplit(entry["url"]).scheme in {"http", "https"} and bool(urlsplit(entry["url"]).netloc)
            for ref, entry in report["citations"].items()
        ]
        rows.append({
            "experiment_id": record["experiment_id"], "report_id": report["report_id"],
            "seconds": record["seconds"], "llm_calls": len(attempts),
            "first_pass": accepted and len(attempts) == 1, "repair": len(attempts) == 2,
            "repair_accepted": accepted and len(attempts) == 2,
            "evidence_status": report["evidence_status"], "generation_status": report["generation_status"],
            "validation_status": report["validation_status"], "resolved_citation_urls": sum(matches),
            "citation_urls": len(matches), "verified_statistics_match": report["verified_statistics"] == statistics,
            "limitations_preserved": set(mandatory_limitations(run, "en")) <= set(report["mandatory_limitations"])
            and report["evidence_limitations"] == original_limitations(run),
            "validation_errors": " | ".join(report["validation_errors"]),
        })
    checks = [a["checks"] for record in records for a in record["attempts"] if "response" in a]
    urls = [ref for check in checks for ref in check["citation_ids"]]
    numeric = [check["prose_without_numbers"] for check in checks if check["prose_without_numbers"] is not None]
    first = sum(row["first_pass"] for row in rows)
    repairs = sum(row["repair"] for row in rows)
    repaired = sum(row["repair_accepted"] for row in rows)
    initial_calls = sum(row["llm_calls"] > 0 for row in rows)
    counts = Counter(row["generation_status"] for row in rows)
    metrics = {
        "experiments": len(rows), "initial_calls": initial_calls, "llm_calls": sum(row["llm_calls"] for row in rows),
        "first_pass": rate(first, initial_calls), "final_validation": rate(first + repaired, len(rows)),
        "repair_frequency": rate(repairs, initial_calls), "repair_success": rate(repaired, repairs),
        "valid_json": rate(sum(c["valid_json"] for c in checks), len(checks)),
        "citation_id_occurrences_valid": rate(sum(ref["valid"] for ref in urls), len(urls)),
        "citation_urls_resolved_to_saved_evidence": rate(sum(r["resolved_citation_urls"] for r in rows),
                                                        sum(r["citation_urls"] for r in rows)),
        "drafts_without_detectable_numbers": rate(sum(numeric), len(numeric)),
        "verified_statistics_match": rate(sum(r["verified_statistics_match"] for r in rows), len(rows)),
        "limitations_preserved": rate(sum(r["limitations_preserved"] for r in rows), len(rows)),
        "generation_status_counts": dict(counts),
        "outcomes": {"First-pass accepted": first, "Accepted after repair": repaired,
                     "Failed": counts["failed"]},
        "worksheet_claims": write_worksheet(records, allowed, statistics),
        "human_review": "pending",
        "controlled_safeguards": verify_safeguards(records, allowed, settings.ollama_model),
    }
    write_csv(RESULTS / "synthesis_experiments.csv", rows)
    write_json(RESULTS / "synthesis_metrics.json", metrics)


if __name__ == "__main__":
    main()
