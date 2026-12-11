from datetime import UTC, datetime, timedelta
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langsmith import tracing_context
from starlette.concurrency import run_in_threadpool

from ..collectors.base import CollectionOptions
from ..schemas import NewsSource
from ..services.finbert import ModelUnavailable
from ..services.sentiment import summarize
from .repository import save_run
from .schemas import AgentRun, CollectionRound, EvidenceDocument, EvidencePackage, EvidenceQuality
from .state import AgentState, NodeTrace, WorkflowContext
from .synthesis_nodes import finalize_report, generate_synthesis, repair_synthesis, route_draft, validate_output

MAX_COLLECTION_ROUNDS = 2
MAX_CONTEXT_CITATIONS = 3


def scoped_records(
    state, context, as_of,
):
    options = state["request"]
    if options.analysis_mode == "historical":
        available = context.sentiment.records(state["ticker"], state["period_start"].date(),
                                              state["period_end"].date(), historical=True)
    else:
        available = []
        for record in context.sentiment.records(state["ticker"], None, None):
            doc = record.document
            timestamp = doc.published_at or doc.source_seen_at or doc.collected_at
            if state["period_start"] <= timestamp <= as_of:
                available.append(record)
    available.sort(key=lambda record: record.status == "context_only")
    selected = available[:state["request"].max_documents]
    return selected, {
        "available": len(available), "selected": len(selected),
        "eligible": sum(record.status != "context_only" for record in selected),
        "scored": sum(record.status == "scored" for record in selected),
        "pending": sum(record.status in {"unscored", "failed"} and record.document.id not in state["attempted_ids"]
                       for record in selected),
    }


def inspect_data(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "inspect_data")
    context = runtime.context
    _, counts = scoped_records(state, context, trace.started_at)
    options = state["request"]
    target = min(context.sentiment.min_sample, options.max_documents)
    first_collection_possible = (
        options.collection_mode == "automatic" and not state["collection_rounds"] and state["enabled_sources"]
    )
    needs_collection = options.refresh or counts["eligible"] < target
    # On interroge les sources seulement si la couverture locale le justifie.
    if first_collection_possible and needs_collection:
        step = "collect_first"
        reason = "Explicit refresh requested." if options.refresh else f"Only {counts['eligible']} eligible records for a working target of {target}."
    elif counts["scored"] < target and counts["pending"] and not state["model_unavailable"]:
        step = "score_missing"
        reason = f"Score {counts['pending']} eligible records without a current prediction. Reuse current scores."
    else:
        step = "use_stored"
        reason = f"Reuse {counts['scored']} current stored predictions."
        if counts["scored"] >= target and counts["pending"]:
            reason += " The working target is met, so remaining predictions are deferred."
        if not counts["eligible"]:
            reason = "No eligible stored text in the requested period."
        if options.collection_mode == "cached_only":
            reason += " Cached-only mode disables collection."
    return trace.finish({"counts": counts, "next_step": step}, decision=step, reason=reason)


async def run_collection(
    state, context, *, follow_up,
):
    trace = NodeTrace(state, "collect_follow_up" if follow_up else "collect")
    options = state["request"]
    sources = [NewsSource.GDELT] if follow_up else state["enabled_sources"]
    result = await context.collection.collect(context.company, CollectionOptions(
        lookback_days=options.lookback_days, limit=options.max_documents,
        gdelt_sort="datedesc" if follow_up else "hybridrel", stop_on_rate_limit=True,
    ), sources=sources)
    issues = [report for report in result.sources if report.status in {"error", "partial"}]
    attempt = CollectionRound(
        number=len(state["collection_rounds"]) + 1, strategy="recency" if follow_up else "relevance",
        retrieved_documents=result.stats.total_retrieved, accepted_documents=result.stats.unique_count,
        new_documents=result.stats.new_count, sources=result.sources,
    )
    warnings = tuple(f"{report.source}: {report.error or report.status}" for report in issues)
    return trace.finish({"collection_rounds": [*state["collection_rounds"], attempt],
                         "source_failures": [*state["source_failures"], *issues]},
                        decision="inspect_again",
                        reason="Recheck storage after the recency-ranked GDELT search." if follow_up
                        else "Recheck storage after querying enabled sources.",
                        status="error" if issues and all(report.status == "error" for report in result.sources)
                        else "partial" if issues else "ok", warnings=warnings,
                        counts={"retrieved": attempt.retrieved_documents, "accepted": attempt.accepted_documents,
                                "new": attempt.new_documents, "sources_with_issues": len(issues)})


async def collect(state, runtime: Runtime[WorkflowContext]):
    return await run_collection(state, runtime.context, follow_up=False)


async def collect_follow_up(state, runtime: Runtime[WorkflowContext]):
    return await run_collection(state, runtime.context, follow_up=True)


def analyze_sentiment(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "analyze_sentiment")
    records, _ = scoped_records(state, runtime.context, trace.started_at)
    pending = [record for record in records if record.status in {"failed", "unscored"}
               and record.document.id not in state["attempted_ids"]]
    ids = state["attempted_ids"] | {record.document.id for record in pending}
    try:
        result = runtime.context.sentiment.score_records(state["ticker"], pending)
    except ModelUnavailable as exc:
        return trace.finish({"attempted_ids": ids, "model_unavailable": True, "analysis_problem": True},
                            decision="aggregate_available", reason="The local FinBERT snapshot is unavailable.",
                            status="error", warnings=(str(exc),), counts={"pending": len(pending), "new_scores": 0})
    problem = bool(result.failures or result.skipped_changed)
    warnings = (f"Local scoring had {len(result.failures)} failures and {result.skipped_changed} changed records.",) if problem else ()
    return trace.finish({"attempted_ids": ids, "analysis_problem": state["analysis_problem"] or problem},
                        decision="aggregate_available", reason="Combine current cached predictions and newly stored scores.",
                        status="partial" if problem else "ok", warnings=warnings,
                        counts={"pending": len(pending), "new_scores": len(result.predictions),
                                "failed": len(result.failures), "changed": result.skipped_changed})


def evidence_document(record):
    doc = record.document
    return EvidenceDocument(
        document_id=doc.id, kind="scored_headline" if record.prediction else "context_only",
        title=doc.title, url=doc.url, source=doc.source, publisher=doc.publisher,
        provenance_sources=sorted({doc.source, *(item.source for item in doc.provenance)}),
        published_at=doc.published_at, source_seen_at=doc.source_seen_at, collected_at=doc.collected_at,
        prediction=record.prediction, historical=doc.historical,
    )


def aggregate(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "aggregate")
    service = runtime.context.sentiment
    records, counts = scoped_records(state, runtime.context, trace.started_at)
    summary = summarize(state["ticker"], records, service.model.revision, service.min_sample)
    scored = [record for record in records if record.prediction is not None]
    context = [record for record in records if record.status == "context_only"][:MAX_CONTEXT_CITATIONS]
    period_end = state["period_end"] if state["request"].analysis_mode == "historical" else trace.started_at
    return trace.finish({"sentiment": summary, "counts": counts, "period_end": period_end,
                         "selected_evidence": [evidence_document(record) for record in [*scored, *context]]},
                        decision="assess_sample", reason="Aggregate distinct records in the selected period using Phase 3 metrics.")


def assess_evidence(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "assess_evidence")
    sentiment = state["sentiment"]
    minimum = runtime.context.sentiment.min_sample
    options = state["request"]
    rounds = state["collection_rounds"]
    gdelt = None
    if rounds:
        gdelt = next((item for item in rounds[0].sources if item.source == NewsSource.GDELT), None)
    known_days = [day for day, row in sentiment.by_publication_date.items() if row.scored_documents]
    quality = EvidenceQuality(
        available_documents=state["counts"]["available"], selected_documents=sentiment.total_documents,
        eligible_documents=sentiment.eligible_documents, scored_documents=sentiment.scored_documents,
        scored_publication_dates=len(known_days), first_scored_publication_date=min(known_days, default=None),
        last_scored_publication_date=max(known_days, default=None),
        scored_without_publication_date=sentiment.scored_documents - sum(sentiment.by_publication_date[day].scored_documents for day in known_days),
        scored_publishers=sum(row.scored_documents > 0 for row in sentiment.by_publisher.values()),
        enabled_collection_sources=state["enabled_sources"], available_evidence_sources=list(sentiment.by_source),
        sources_with_issues=sorted({item.source for item in state["source_failures"]}),
        eligible_document_coverage=sentiment.coverage,
        opposing_sentiment_labels=bool(sentiment.label_counts.positive and sentiment.label_counts.negative),
        minimum_sample=minimum, minimum_sample_reached=sentiment.scored_documents >= minimum,
    )
    step = "finalize"
    if quality.minimum_sample_reached:
        reason = "The scored sample reached the configured presentation threshold."
    elif options.collection_mode == "cached_only":
        reason = "Cached-only mode preserves the available evidence without a collection round."
    elif gdelt and gdelt.http_status == 429:
        reason = "GDELT is rate limited. Preserve stored evidence and skip a follow-up."
    elif len(rounds) >= MAX_COLLECTION_ROUNDS:
        reason = "The two-round collection budget is exhausted."
    elif state["model_unavailable"]:
        reason = "Additional collection cannot resolve the unavailable local model."
    elif sentiment.eligible_documents >= min(minimum, options.max_documents):
        reason = "Eligible coverage reached the working target. Follow-up collection would not resolve the remaining gap."
    elif gdelt and gdelt.status in {"ok", "empty"}:
        step = "expand_with_recency"
        reason = "GDELT responded, and the eligible sample is below target. Try one recency-ranked search."
    else:
        reason = "No successful GDELT round supports a follow-up search."
    return trace.finish({"quality": quality, "next_step": step}, decision=step, reason=reason)


def prepare_evidence(state, runtime: Runtime[WorkflowContext]):
    trace = NodeTrace(state, "prepare_evidence")
    quality = state["quality"]
    summary = state["sentiment"]
    historical = state["request"].analysis_mode == "historical"
    temporal_limit = ("Historical evidence uses original publication dates within the selected UTC calendar days."
                      if historical else "The lookback uses publication time, then source observation time, then collection time.")
    evidence = EvidencePackage(
        company=runtime.context.company.name, ticker=state["ticker"], period_start=state["period_start"],
        period_end=state["period_end"], sentiment=summary, documents=state["selected_evidence"],
        limitations=["Opposing sentiment labels do not establish factual contradictions.",
                     "Publisher diversity alone does not establish reliability.",
                     temporal_limit,
                     "Context-only citations are limited to three records."],
    )
    warnings = []
    if summary.insufficient_sample_warning:
        warnings.append(summary.insufficient_sample_warning)
    if quality.scored_without_publication_date:
        warnings.append(f"{quality.scored_without_publication_date} scored records have unknown publication dates.")
    status = "completed" if quality.minimum_sample_reached else "insufficient_data"
    if status == "completed" and (state["source_failures"] or state["analysis_problem"]):
        status = "partial"
    return trace.finish({"evidence": evidence, "status": status}, decision=status,
                        reason="Return the structured evidence and the final local trace.", warnings=tuple(warnings),
                        counts={**state["counts"], "citations": len(evidence.documents)})


def next_step(state):
    return state["next_step"]


def start_route(state):
    return "generate_synthesis" if state.get("saved_run_synthesis") else "inspect_data"


def after_evidence(state):
    return "persist_evidence" if state.get("synthesize") else END


def make_run(state):
    return AgentRun(
        run_id=state["run_id"], ticker=state["ticker"], request=state["request"],
        analysis_mode=state["request"].analysis_mode, as_of_date=state["request"].as_of_date,
        lookback_days=state["request"].lookback_days,
        started_at=state["started_at"], finished_at=state["trace"][-1].finished_at, status=state["status"],
        collection_rounds=state["collection_rounds"], source_failures=state["source_failures"],
        evidence_quality=state["quality"], evidence=state["evidence"], warnings=state["warnings"], trace=state["trace"],
    )


async def persist_evidence(state, runtime: Runtime[WorkflowContext]):
    # The report references an already saved run through a foreign key.
    run = make_run(state)
    await run_in_threadpool(save_run, runtime.context.sentiment.engine, run)
    return {"report_run": run}


def build_graph():
    graph = StateGraph(AgentState, context_schema=WorkflowContext)
    for node in (inspect_data, collect, analyze_sentiment, aggregate, assess_evidence, collect_follow_up, prepare_evidence):
        graph.add_node(node.__name__, node)
    graph.add_node("persist_evidence", persist_evidence)
    graph.add_node("generate_synthesis", generate_synthesis)
    graph.add_node("validate_synthesis", validate_output)
    graph.add_node("repair_synthesis", repair_synthesis)
    graph.add_node("finalize_report", finalize_report)
    graph.add_conditional_edges(START, start_route, ["inspect_data", "generate_synthesis"])
    graph.add_conditional_edges("inspect_data", next_step, {
        "collect_first": "collect", "score_missing": "analyze_sentiment", "use_stored": "aggregate",
    })
    graph.add_edge("collect", "inspect_data")
    graph.add_edge("analyze_sentiment", "aggregate")
    graph.add_edge("aggregate", "assess_evidence")
    graph.add_conditional_edges("assess_evidence", next_step, {
        "expand_with_recency": "collect_follow_up", "finalize": "prepare_evidence",
    })
    graph.add_edge("collect_follow_up", "inspect_data")
    graph.add_conditional_edges("prepare_evidence", after_evidence, ["persist_evidence", END])
    graph.add_edge("persist_evidence", "generate_synthesis")
    graph.add_conditional_edges("generate_synthesis", route_draft, ["validate_synthesis", "finalize_report"])
    graph.add_conditional_edges("validate_synthesis", next_step, ["repair_synthesis", "finalize_report"])
    graph.add_conditional_edges("repair_synthesis", route_draft, ["validate_synthesis", "finalize_report"])
    graph.add_edge("finalize_report", END)
    return graph.compile()


class AgentWorkflow:
    def __init__(self):
        self.graph = build_graph()

    async def invoke(self, state, context):
        with tracing_context(enabled=False):
            return await self.graph.ainvoke(state, {"recursion_limit": 24}, context=context)

    async def synthesize(self, run, context):
        result = await self.invoke({"saved_run_synthesis": True, "run_id": run.run_id, "report_run": run,
                                    "trace": [], "warnings": []}, context)
        return result["report"]

    async def run(self, context, options, *, synthesize=False):
        started = datetime.now(UTC)
        historical = options.analysis_mode == "historical"
        period_start, period_end = (options.historical_period() if historical
                                    else (started - timedelta(days=options.lookback_days), started))
        state = {
            "run_id": uuid4(), "ticker": context.company.ticker, "started_at": started,
            "period_start": period_start, "period_end": period_end, "request": options,
            "enabled_sources": [] if historical else context.collection.enabled_sources(context.company), "collection_rounds": [],
            "source_failures": [], "attempted_ids": set(), "analysis_problem": False,
            "model_unavailable": False, "warnings": [], "trace": [], "synthesize": synthesize,
        }
        result = await self.invoke(state, context)
        if synthesize:
            from ..report_schemas import AgentRunWithReport

            return AgentRunWithReport(**result["report_run"].model_dump(), report=result["report"])
        run = make_run(result)
        await run_in_threadpool(save_run, context.sentiment.engine, run)
        return run
