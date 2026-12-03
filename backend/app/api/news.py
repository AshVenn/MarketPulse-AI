import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.exc import SQLAlchemyError

from ..collectors.base import CollectionOptions
from ..companies import Company
from ..news_repository import list_news
from ..schemas import CollectionResponse, NewsPage, NewsSource

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["news"])


def require_company(request: Request, ticker: str) -> Company:
    company = request.app.state.companies.get(ticker)
    if company is None:
        raise HTTPException(status_code=404, detail="Unsupported ticker symbol")
    return company


SupportedCompany = Annotated[Company, Depends(require_company)]


@router.get("/companies", summary="List supported companies")
def companies(request: Request) -> list[Company]:
    return request.app.state.companies.list()


@router.post("/collect/{ticker}", summary="Collect and store news for a company", responses={
    404: {"description": "Unsupported ticker symbol"},
    503: {"description": "All enabled sources failed", "model": CollectionResponse},
})
async def collect_news(
    request: Request,
    response: Response,
    company: SupportedCompany,
    lookback_days: Annotated[int | None, Query(ge=1, le=90, description="Lookback in days")] = None,
    limit: Annotated[int | None, Query(ge=1, le=50, description="Maximum candidates processed per source")] = None,
) -> CollectionResponse:
    settings = request.app.state.settings
    options = CollectionOptions(lookback_days or settings.collection_lookback_days,
                                limit or settings.collection_limit_per_source)
    try:
        result = await request.app.state.collection.collect(company, options)
    except SQLAlchemyError:
        logger.exception("Could not persist news for %s", company.ticker)
        raise HTTPException(status_code=500, detail="Could not store collected documents") from None
    if all(source.status in {"error", "disabled"} for source in result.sources):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result


@router.get("/news/{ticker}", summary="List stored news for a company")
def stored_news(
    request: Request,
    company: SupportedCompany,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
    source: NewsSource | None = None,
) -> NewsPage:
    try:
        documents, total = list_news(request.app.state.database, company.ticker, limit, offset, source)
    except SQLAlchemyError:
        logger.exception("Could not read news for %s", company.ticker)
        raise HTTPException(status_code=500, detail="Could not read stored documents") from None
    return NewsPage(ticker=company.ticker, total=total, offset=offset, limit=limit, documents=documents)
