from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from ..agents.repository import get_run
from ..agents.schemas import AnalysisMode
from ..agents.state import WorkflowContext
from ..config import DEFAULT_REPORT_LANGUAGE
from ..report_repository import get_report, list_reports
from ..report_schemas import Language, Report, ReportPage

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.post("/generate/{run_id}", summary="Generate a local synthesis from saved evidence")
async def generate(request: Request, run_id: UUID, language: Language = DEFAULT_REPORT_LANGUAGE,
                   regenerate: bool = False) -> Report:
    app = request.app.state
    run = await run_in_threadpool(get_run, app.database, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    selected_language = language if "language" in request.query_params else app.settings.report_language
    if run.request.analysis_mode == "historical":
        selected_language = "en"
    context = WorkflowContext(ollama=app.ollama, report_engine=app.database, language=selected_language,
                              regenerate=regenerate)
    return await app.agent.synthesize(run, context)


@router.get("/{report_id}", summary="Read a saved synthesis")
def retrieve(request: Request, report_id: UUID) -> Report:
    report = get_report(request.app.state.database, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.get("", summary="List saved syntheses")
def history(request: Request, ticker: str | None = None,
            limit: Annotated[int, Query(ge=1, le=100)] = 25, offset: Annotated[int, Query(ge=0)] = 0,
            language: Language | None = None, validated: bool | None = None, run_id: UUID | None = None,
            analysis_mode: AnalysisMode | None = None, as_of_date: date | None = None,
            lookback_days: Annotated[int | None, Query(ge=1, le=90)] = None) -> ReportPage:
    if ticker is not None:
        company = request.app.state.companies.get(ticker)
        if company is None:
            raise HTTPException(status_code=404, detail="Unsupported ticker symbol")
        ticker = company.ticker
    return list_reports(request.app.state.database, ticker, limit, offset, language, validated, run_id,
                        analysis_mode, as_of_date, lookback_days)
