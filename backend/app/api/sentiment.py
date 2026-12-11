from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import ValidationError

from ..agents.schemas import AnalysisMode, AnalysisWindow
from ..schemas import NewsSource
from ..sentiment_schemas import AnalysisResponse, AnalysisStatus, Label, SentimentPage, SentimentSummary
from ..services.finbert import ModelUnavailable
from .news import SupportedCompany

router = APIRouter(prefix="/api", tags=["sentiment"])


def date_range(date_from: date | None = None, date_to: date | None = None,
               analysis_mode: AnalysisMode = "live", as_of_date: date | None = None,
               lookback_days: Annotated[int, Query(ge=1, le=90)] = 45):
    try:
        window = AnalysisWindow(analysis_mode=analysis_mode, as_of_date=as_of_date, lookback_days=lookback_days)
    except ValidationError as exc:
        raise HTTPException(422, exc.errors()[0]["msg"]) from exc
    if analysis_mode == "historical":
        if date_from or date_to:
            raise HTTPException(422, "Use the as-of date and lookback for historical analysis.")
        start, end = window.historical_period()
        return start.date(), end.date(), True
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from must be on or before date_to")
    return date_from, date_to, False


Dates = Annotated[tuple[date | None, date | None, bool], Depends(date_range)]


@router.post("/analyze/{ticker}", responses={503: {"description": "Cached FinBERT is unavailable"}})
def analyze(request: Request, company: SupportedCompany, dates: Dates, force: bool = False) -> AnalysisResponse:
    start, end, historical = dates
    try:
        return request.app.state.sentiment.analyze(company.ticker, start, end, force=force, historical=historical)
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/sentiment/{ticker}")
def sentiment(request: Request, company: SupportedCompany, dates: Dates) -> SentimentSummary:
    start, end, historical = dates
    return request.app.state.sentiment.summary(company.ticker, start, end, historical=historical)


@router.get("/sentiment/{ticker}/documents")
def documents(
    request: Request, company: SupportedCompany, dates: Dates,
    limit: Annotated[int, Query(ge=1, le=100)] = 25, offset: Annotated[int, Query(ge=0)] = 0,
    source: NewsSource | None = None, status: AnalysisStatus | None = None, label: Label | None = None,
) -> SentimentPage:
    start, end, historical = dates
    records = request.app.state.sentiment.records(company.ticker, start, end, historical=historical)
    selected = [record for record in records if (
        (source is None or source in {record.document.source, *(item.source for item in record.document.provenance)})
        and (status is None or record.status == status)
        and (label is None or (record.prediction and record.prediction.predicted_label == label))
    )]
    return SentimentPage(ticker=company.ticker, total=len(selected), limit=limit, offset=offset,
                         documents=selected[offset:offset + limit])
