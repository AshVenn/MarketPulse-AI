from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from langgraph.runtime import Runtime
from starlette.concurrency import run_in_threadpool

from ..report_repository import find_report, save_report
from ..report_schemas import Report
from ..services.ollama import OllamaUnavailable, inference_metrics
from ..services.synthesis import (
    build_prompt, mandatory_limitations, original_limitations, prompt_hash, synthesis_format,
    validate_synthesis, verified_statistics,
)
from .state import NodeTrace, WorkflowContext

SYNTHESIS_NODES = {"generate_synthesis", "repair_synthesis", "validate_synthesis", "finalize_report"}


async def request_draft(job, ollama, messages):
    started = perf_counter()
    try:
        response = await ollama.chat(messages, job["format"])
    except OllamaUnavailable as exc:
        job["errors"].append(str(exc))
        job["status"] = "unavailable" if not job["attempts"] else "failed"
        metrics = {"error": str(exc)}
    else:
        job["status"] = "draft"
        job["response"] = response
        metrics = inference_metrics(response)
    metrics["request_ms"] = 1000 * (perf_counter() - started)
    job["attempts"].append(metrics)


async def generate_synthesis(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "generate_synthesis")
    context = runtime.context
    run = state["report_run"]
    settings = context.ollama.settings
    job = {
        "started": perf_counter(), "status": "skipped", "attempts": [], "errors": [],
        "text": None, "identity": None, "input_hash": None, "allowed": {}, "cached": None,
    }
    if run.evidence_quality.scored_documents == 0 or not any(doc.prediction for doc in run.evidence.documents):
        return trace.finish({"report_job": job}, decision="finalize_report",
                            reason="The historical evidence has no usable scored headlines.")

    try:
        messages, allowed = build_prompt(run, context.language, settings)
        output_format = synthesis_format(context.language, allowed)
        job.update(messages=messages, allowed=allowed, format=output_format)
        identity = await context.ollama.model_identity()
        key = prompt_hash(messages, identity, settings, context.language, output_format)
        job.update(identity=identity, input_hash=key)
        if not context.regenerate:
            job["cached"] = await run_in_threadpool(find_report, context.report_engine, run.run_id, key)
        if job["cached"] is None:
            await request_draft(job, context.ollama, messages)
    except OllamaUnavailable as exc:
        job["status"] = "unavailable"
        job["errors"].append(str(exc))
    except ValueError as exc:
        job["status"] = "failed"
        job["errors"].append(str(exc))

    proceed = job["status"] == "draft"
    return trace.finish(
        {"report_job": job}, decision="validate_synthesis" if proceed else "finalize_report",
        reason="Received a local model response." if proceed else
        "Reused a validated report." if job["cached"] else "No new synthesis draft is available.",
        status="error" if job["errors"] else "ok", warnings=tuple(job["errors"]),
    )


def validate_output(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "validate_synthesis")
    job = state["report_job"]
    try:
        job["text"] = validate_synthesis(job["response"], job["allowed"], job["identity"]["name"],
                                         runtime.context.language)
    except ValueError as exc:
        job["errors"].append(str(exc))
        job["status"] = "failed"
        reason = str(exc)
        decision = "repair_synthesis" if len(job["attempts"]) == 1 else "finalize_report"
    else:
        job["status"] = "generated"
        reason = "The draft passed structural and citation checks."
        decision = "finalize_report"
    job["attempts"][-1]["validation_ms"] = 1000 * (perf_counter() - trace.started_timer)
    return trace.finish({"report_job": job, "next_step": decision}, decision=decision, reason=reason,
                        status="ok" if job["text"] else "error")


async def repair_synthesis(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "repair_synthesis")
    job = state["report_job"]
    # Repair starts with the original evidence and validation error, omitting the rejected draft.
    messages = [dict(message) for message in job["messages"]]
    instruction = "\nCorrige ce rejet dans le nouveau JSON : " if runtime.context.language == "fr" else "\nCorrect this rejection in the new JSON: "
    messages[0]["content"] += instruction + job["errors"][-1]
    await request_draft(job, runtime.context.ollama, messages)
    proceed = job["status"] == "draft"
    return trace.finish({"report_job": job}, decision="validate_synthesis" if proceed else "finalize_report",
                        reason="The single repair attempt has finished.", status="ok" if proceed else "error")


async def finalize_report(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "finalize_report")
    job = state["report_job"]
    context = runtime.context
    run = state["report_run"]
    updates = trace.finish({}, decision=job["status"] if not job["cached"] else "reuse",
                           reason="Finalize the report without changing the saved agent run.")
    if job["cached"]:
        return {**updates, "report": job["cached"]}

    citations = {}
    if job["text"]:
        for identifier in job["text"]["citations"]:
            document = job["allowed"][identifier]
            citations[identifier] = document.model_dump(mode="json", exclude={"prediction"})
    identity = job["identity"] or {}
    limitations = mandatory_limitations(run, context.language)
    if job["allowed"] and len(job["allowed"]) < len(run.evidence.documents):
        message = ("Une partie des références a été écartée pour respecter la fenêtre du modèle."
                   if context.language == "fr" else "Some references were omitted to fit the model context.")
        limitations.append(message)
    report = Report(
        report_id=uuid4(), run_id=run.run_id, ticker=run.ticker, company=run.evidence.company,
        analysis_mode=run.request.analysis_mode, as_of_date=run.request.as_of_date,
        lookback_days=run.request.lookback_days, datasets=run.evidence.sentiment.datasets,
        language=context.language, created_at=datetime.now(UTC),
        model_name=identity.get("name", context.ollama.settings.ollama_model),
        model_digest=identity.get("digest"), model_details=job["identity"], input_hash=job["input_hash"],
        period_start=run.evidence.period_start, period_end=run.evidence.period_end, workflow_status=run.status,
        evidence_status="sufficient_data" if run.evidence_quality.minimum_sample_reached else "insufficient_data",
        generation_status=job["status"], validation_status="passed" if job["text"] else
        "failed" if any("validation_ms" in item for item in job["attempts"]) else "not_run",
        verified_statistics=verified_statistics(run), synthesis=job["text"], citations=citations,
        mandatory_limitations=limitations, evidence_limitations=original_limitations(run),
        validation_errors=job["errors"], attempt_metrics=job["attempts"],
        duration_ms=round(1000 * (perf_counter() - job["started"])),
        trace=[step for step in updates["trace"] if step.node in SYNTHESIS_NODES],
    )
    updates["report"] = await run_in_threadpool(save_report, context.report_engine, report, context.regenerate)
    return updates


def route_draft(state):
    return "validate_synthesis" if state["report_job"]["status"] == "draft" else "finalize_report"
