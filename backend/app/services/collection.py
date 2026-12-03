import asyncio
import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from hashlib import sha256
from time import perf_counter

from sqlalchemy import Engine
from starlette.concurrency import run_in_threadpool

from ..collectors.base import CollectionOptions, Collector, CollectorResult, RawArticle, SourceError
from ..companies import Company
from ..news_repository import save_documents
from ..schemas import CollectionResponse, CollectionStats, NewsDocument, NewsSource, SourceReport
from .preprocessing import canonicalize_url, clean_html, is_relevant, parse_timestamp, within_lookback

logger = logging.getLogger(__name__)


def normalize_article(
    article: RawArticle, company: Company, source: NewsSource, collected_at: datetime
) -> NewsDocument | None:
    title = clean_html(article.title)
    url = article.url.strip()
    canonical_url = canonicalize_url(url)
    if not title or not canonical_url:
        return None
    return NewsDocument(
        id=sha256(f"{company.ticker}\n{canonical_url}".encode()).hexdigest(),
        ticker=company.ticker,
        company=company.name,
        title=title,
        description=clean_html(article.description) or None,
        url=url,
        canonical_url=canonical_url,
        source=source,
        publisher=clean_html(article.publisher) or None,
        published_at=parse_timestamp(article.published_at),
        source_seen_at=parse_timestamp(article.source_seen_at),
        collected_at=collected_at,
    )


async def collect_source(
    collector: Collector, company: Company, options: CollectionOptions
) -> CollectorResult:
    try:
        return await collector.collect(company, options)
    except SourceError as exc:
        logger.warning("%s collection failed for %s: %s", collector.source, company.ticker, exc)
        return CollectorResult(SourceReport(source=collector.source, status="error", error=str(exc),
                                            http_status=exc.http_status, retry_after_seconds=exc.retry_after_seconds))
    except Exception:
        logger.exception("Unexpected %s collector error for %s", collector.source, company.ticker)
        error = "Source could not be processed"
    return CollectorResult(SourceReport(source=collector.source, status="error", error=error))


class CollectionService:
    def __init__(self, database: Engine, collectors: Sequence[Collector]) -> None:
        self._database = database
        self._collectors = collectors

    def enabled_sources(self, company: Company) -> list[NewsSource]:
        return [collector.source for collector in self._collectors if collector.enabled
                and (collector.source != NewsSource.SEC_EDGAR or company.sec_cik is not None)]

    async def collect(
        self, company: Company, options: CollectionOptions, *, sources: Sequence[NewsSource] | None = None,
    ) -> CollectionResponse:
        start = perf_counter()
        batches = await asyncio.gather(*(
            collect_source(collector, company, options) for collector in self._collectors
            if sources is None or (collector.enabled and collector.source in sources)
        ))
        collected_at = datetime.now(UTC)
        relevant = []
        reports = []
        irrelevant = outside_lookback = 0
        for batch in batches:
            report = batch.report
            invalid = 0
            for article in batch.articles:
                document = normalize_article(article, company, report.source, collected_at)
                if document is None:
                    invalid += 1
                elif not within_lookback(document.published_at, document.source_seen_at, collected_at, options.lookback_days):
                    outside_lookback += 1
                elif not is_relevant(company, document.title, document.description):
                    irrelevant += 1
                else:
                    relevant.append(document)
            if invalid:
                report.malformed += invalid
                report.status = "error" if report.malformed == report.retrieved else "partial"
                report.error = report.error or "Source contained invalid titles or links"
            reports.append(report)

        documents, new_count = await run_in_threadpool(save_documents, self._database, relevant)
        stats = CollectionStats(
            total_retrieved=sum(report.retrieved for report in reports),
            retrieved_by_source={report.source: report.retrieved for report in reports},
            failed_sources=[report.source for report in reports if report.status == "error"],
            malformed_removed=sum(report.malformed for report in reports),
            irrelevant_removed=irrelevant,
            outside_lookback_removed=outside_lookback,
            duplicates_removed=len(relevant) - len(documents),
            unique_count=len(documents),
            new_count=new_count,
            duration_ms=round((perf_counter() - start) * 1000),
        )
        return CollectionResponse(ticker=company.ticker, lookback_days=options.lookback_days,
                                  limit_per_source=options.limit, sources=reports, stats=stats,
                                  documents=documents)
