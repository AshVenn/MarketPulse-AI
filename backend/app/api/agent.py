from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request

from ..agents.repository import get_run, list_runs
from ..agents.schemas import AgentOptions, AgentRun, AgentRunPage, AnalysisMode
from ..agents.state import WorkflowContext
from ..config import DEFAULT_REPORT_LANGUAGE
from ..report_schemas import AgentRunWithReport, Language
from .news import SupportedCompany

router = APIRouter(prefix="/api/agent", tags=["agent"])


class AgentRequest(AgentOptions):
    synthesize: bool = False
    language: Language = DEFAULT_REPORT_LANGUAGE
    regenerate: bool = False


@router.post("/run/{ticker}", summary="Run the local evidence workflow")
async def run_agent(request: Request, company: SupportedCompany,
                    options: Annotated[AgentRequest, Query()]) -> AgentRunWithReport | AgentRun:
    app = request.app.state
    language = options.language if "language" in request.query_params else app.settings.report_language
    if options.analysis_mode == "historical":
        language = "en"
    context = WorkflowContext(company, app.collection, app.sentiment, app.ollama, app.database,
                              language, options.regenerate)
    original_options = AgentOptions.model_validate(options.model_dump(exclude={"synthesize", "language", "regenerate"}))
    return await app.agent.run(context, original_options, synthesize=options.synthesize)


@router.get("/runs/{run_id}", summary="Read one stored workflow run")
def read_run(request: Request, run_id: UUID) -> AgentRun:
    run = get_run(request.app.state.database, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    return run


@router.get("/runs", summary="List stored workflow runs")
def run_history(
    request: Request, ticker: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25, offset: Annotated[int, Query(ge=0)] = 0,
    analysis_mode: AnalysisMode | None = None, as_of_date: date | None = None,
    lookback_days: Annotated[int | None, Query(ge=1, le=90)] = None,
) -> AgentRunPage:
    if ticker is not None:
        company = request.app.state.companies.get(ticker)
        if company is None:
            raise HTTPException(status_code=404, detail="Unsupported ticker symbol")
        ticker = company.ticker
    return list_runs(request.app.state.database, ticker, limit, offset, analysis_mode, as_of_date, lookback_days)
