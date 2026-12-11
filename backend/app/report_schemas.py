from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field

from .agents.schemas import AgentRun, AnalysisMode, TraceStep

Language = Literal["fr", "en"]


class ReportItem(BaseModel):
    report_id: UUID
    run_id: UUID
    ticker: str
    language: Language
    created_at: AwareDatetime
    generation_status: Literal["generated", "skipped", "failed", "unavailable"]
    validation_status: Literal["passed", "failed", "not_run"]
    analysis_mode: AnalysisMode = "live"
    as_of_date: date | None = None
    lookback_days: int | None = None


class Report(ReportItem):
    datasets: list[str] = Field(default_factory=list)
    model_name: str
    model_digest: str | None = None
    model_details: dict | None = None
    company: str
    period_start: AwareDatetime
    period_end: AwareDatetime
    evidence_status: Literal["insufficient_data", "sufficient_data"]
    workflow_status: str
    verified_statistics: dict
    synthesis: dict | None = None
    citations: dict
    mandatory_limitations: list[str]
    evidence_limitations: list[str]
    validation_errors: list[str]
    attempt_metrics: list[dict]
    duration_ms: int
    input_hash: str | None = None
    trace: list[TraceStep]


class AgentRunWithReport(AgentRun):
    report: Report


class ReportPage(BaseModel):
    total: int
    limit: int
    offset: int
    reports: list[ReportItem]
