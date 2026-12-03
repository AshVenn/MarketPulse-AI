from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..schemas import NewsSource
from ..sentiment_schemas import AnalysisResponse, AnalysisStatus, Label, SentimentPage, SentimentSummary
from ..services.finbert import ModelUnavailable
from .news import SupportedCompany

router = APIRouter(prefix="/api", tags=["sentiment"])


def date_range(date_from: date | None = None, date_to: date | None = None) -> tuple[date | None, date | None]:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from must be on or before date_to")
    return date_from, date_to


Dates = Annotated[tuple[date | None, date | None], Depends(date_range)]


@router.post("/analyze/{ticker}", responses={503: {"description": "Cached FinBERT is unavailable"}})
def analyze(request: Request, company: SupportedCompany, dates: Dates, force: bool = False) -> AnalysisResponse:
    try:
        return request.app.state.sentiment.analyze(company.ticker, *dates, force=force)
    except ModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/sentiment/{ticker}")
def sentiment(request: Request, company: SupportedCompany, dates: Dates) -> SentimentSummary:
    return request.app.state.sentiment.summary(company.ticker, *dates)


@router.get("/sentiment/{ticker}/documents")
def documents(
    request: Request, company: SupportedCompany, dates: Dates,
    limit: Annotated[int, Query(ge=1, le=100)] = 25, offset: Annotated[int, Query(ge=0)] = 0,
    source: NewsSource | None = None, status: AnalysisStatus | None = None, label: Label | None = None,
) -> SentimentPage:
    records = request.app.state.sentiment.records(company.ticker, *dates)
    selected = [record for record in records if (
        (source is None or source in {record.document.source, *(item.source for item in record.document.provenance)})
        and (status is None or record.status == status)
        and (label is None or (record.prediction and record.prediction.predicted_label == label))
    )]
    return SentimentPage(ticker=company.ticker, total=len(selected), limit=limit, offset=offset,
                         documents=selected[offset:offset + limit])
