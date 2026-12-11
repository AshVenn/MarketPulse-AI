import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID

from typing_extensions import TypedDict

from ..companies import Company
from ..config import DEFAULT_REPORT_LANGUAGE
from ..schemas import NewsSource, SourceReport
from ..sentiment_schemas import SentimentSummary
from ..services.collection import CollectionService
from ..services.sentiment import SentimentService
from .schemas import (
    AgentOptions, CollectionRound, EvidenceDocument, EvidencePackage, EvidenceQuality, RunStatus, TraceStep,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WorkflowContext:
    company: Company = None
    collection: CollectionService = None
    sentiment: SentimentService = None
    ollama: object = None
    report_engine: object = None
    language: str = DEFAULT_REPORT_LANGUAGE
    regenerate: bool = False


class AgentState(TypedDict, total=False):
    run_id: UUID
    ticker: str
    started_at: datetime
    period_start: datetime
    period_end: datetime
    request: AgentOptions
    counts: dict[str, int]
    next_step: str
    enabled_sources: list[NewsSource]
    collection_rounds: list[CollectionRound]
    source_failures: list[SourceReport]
    attempted_ids: set[str]
    analysis_problem: bool
    model_unavailable: bool
    sentiment: SentimentSummary
    quality: EvidenceQuality
    selected_evidence: list[EvidenceDocument]
    evidence: EvidencePackage
    warnings: list[str]
    trace: list[TraceStep]
    status: RunStatus
    synthesize: bool
    saved_run_synthesis: bool
    report_run: object
    report_job: dict
    report: object


class NodeTrace:
    def __init__(self, state, node):
        self.state = state
        self.node = node
        self.started_at = datetime.now(UTC)
        self.started_timer = perf_counter()

    def finish(
        self, updates, *, decision, reason,
        status = "ok", warnings=(), counts=None,
    ):
        step = TraceStep(
            node=self.node, started_at=self.started_at, finished_at=datetime.now(UTC),
            duration_ms=round(1000 * (perf_counter() - self.started_timer)), status=status,
            input_counts=self.state.get("counts", {}),
            output_counts=counts if counts is not None else updates.get("counts", self.state.get("counts", {})),
            decision=decision, reason=reason, warnings=list(warnings),
        )
        logger.info("Agent %s %s %s: %s", self.state["run_id"], self.node, decision, reason)
        return {**updates, "trace": [*self.state["trace"], step],
                "warnings": list(dict.fromkeys([*self.state["warnings"], *warnings]))}
