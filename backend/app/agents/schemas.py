from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from ..schemas import HistoricalProvenance, NewsSource, SourceReport
from ..sentiment_schemas import SentimentPrediction, SentimentSummary

RunStatus = Literal["completed", "partial", "insufficient_data"]
CollectionMode = Literal["cached_only", "automatic"]
AnalysisMode = Literal["live", "historical"]


class AnalysisWindow(BaseModel):
    analysis_mode: AnalysisMode = "live"
    as_of_date: date | None = None
    lookback_days: int = Field(default=45, ge=1, le=90)

    @model_validator(mode="after")
    def validate_reference(self) -> "AnalysisWindow":
        if self.analysis_mode == "historical":
            if (not self.as_of_date or self.as_of_date >= datetime.now(UTC).date()
                    or self.as_of_date.toordinal() < self.lookback_days):
                raise ValueError("Historical analysis requires a past UTC reference date.")
        elif self.as_of_date is not None:
            raise ValueError("An as-of date requires historical analysis.")
        return self

    def historical_period(self):
        return (datetime.combine(self.as_of_date - timedelta(days=self.lookback_days - 1), time.min, UTC),
                datetime.combine(self.as_of_date, time.max, UTC))


class AgentOptions(AnalysisWindow):
    max_documents: int = Field(default=25, ge=1, le=50)
    collection_mode: CollectionMode = "cached_only"
    refresh: bool = False

    @model_validator(mode="after")
    def validate_refresh(self) -> "AgentOptions":
        if self.analysis_mode == "historical":
            if self.refresh:
                raise ValueError("Historical analysis cannot request a refresh.")
            self.collection_mode = "cached_only"
        if self.refresh and self.collection_mode == "cached_only":
            raise ValueError("refresh requires automatic collection mode")
        return self


class TraceStep(BaseModel):
    node: str
    started_at: AwareDatetime
    finished_at: AwareDatetime
    duration_ms: int
    status: Literal["ok", "partial", "error"]
    input_counts: dict[str, int]
    output_counts: dict[str, int]
    decision: str
    reason: str
    warnings: list[str]


class CollectionRound(BaseModel):
    number: int
    strategy: Literal["relevance", "recency"]
    retrieved_documents: int
    accepted_documents: int
    new_documents: int
    sources: list[SourceReport]


class EvidenceQuality(BaseModel):
    available_documents: int
    selected_documents: int
    eligible_documents: int
    scored_documents: int
    scored_publication_dates: int
    scored_without_publication_date: int
    first_scored_publication_date: date | None
    last_scored_publication_date: date | None
    scored_publishers: int
    enabled_collection_sources: list[NewsSource]
    available_evidence_sources: list[NewsSource]
    sources_with_issues: list[NewsSource]
    eligible_document_coverage: float | None
    opposing_sentiment_labels: bool
    minimum_sample: int
    minimum_sample_reached: bool


class EvidenceDocument(BaseModel):
    document_id: str
    kind: Literal["scored_headline", "context_only"]
    title: str
    url: str
    source: NewsSource
    provenance_sources: list[NewsSource]
    publisher: str | None
    published_at: AwareDatetime | None
    source_seen_at: AwareDatetime | None
    collected_at: AwareDatetime
    prediction: SentimentPrediction | None
    historical: HistoricalProvenance | None = None


class EvidencePackage(BaseModel):
    company: str
    ticker: str
    period_start: AwareDatetime
    period_end: AwareDatetime
    sentiment: SentimentSummary
    documents: list[EvidenceDocument]
    limitations: list[str]


class AgentRunItem(BaseModel):
    run_id: UUID
    ticker: str
    status: RunStatus
    started_at: AwareDatetime
    finished_at: AwareDatetime
    analysis_mode: AnalysisMode = "live"
    as_of_date: date | None = None
    lookback_days: int | None = None


class AgentRun(AgentRunItem):
    request: AgentOptions
    collection_rounds: list[CollectionRound]
    source_failures: list[SourceReport]
    evidence_quality: EvidenceQuality
    evidence: EvidencePackage
    warnings: list[str]
    trace: list[TraceStep]


class AgentRunPage(BaseModel):
    total: int
    limit: int
    offset: int
    runs: list[AgentRunItem]
