import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from time import monotonic
from typing import Protocol

import httpx

from ..companies import Company
from ..schemas import NewsSource, SourceReport


@dataclass(frozen=True)
class CollectionOptions:
    lookback_days: int
    limit: int


@dataclass(frozen=True)
class RawArticle:
    title: str
    url: str
    description: str | None = None
    publisher: str | None = None
    published_at: str | None = None
    source_seen_at: str | None = None


@dataclass
class CollectorResult:
    report: SourceReport
    articles: list[RawArticle] = field(default_factory=list)


class Collector(Protocol):
    source: NewsSource

    async def collect(self, company: Company, options: CollectionOptions) -> CollectorResult: ...


class SourceError(Exception):
    pass


def parsed_result(
    source: NewsSource, articles: list[RawArticle], retrieved: int
) -> CollectorResult:
    malformed = retrieved - len(articles)
    if malformed:
        status = "partial" if articles else "error"
        return CollectorResult(SourceReport(
            source=source, status=status, retrieved=retrieved, malformed=malformed,
            error="Some source entries were missing a title or usable link" if articles
            else "Source entries did not contain usable titles and links",
        ), articles)
    return CollectorResult(SourceReport(
        source=source, status="ok" if articles else "empty", retrieved=retrieved,
    ), articles)


def retry_after_seconds(value: str | None) -> float:
    if not value:
        return 0.0
    try:
        if value.isascii() and value.isdigit():
            return float(value)
        return max(0.0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return 0.0


class SourceHttpClient:
    def __init__(self, client: httpx.AsyncClient, retries: int, minimum_interval: float) -> None:
        self._client = client
        self._retries = retries
        self._interval = minimum_interval
        self._next_request = 0.0
        self._lock = asyncio.Lock()

    async def get(self, url: str, params: dict[str, str], accept: str) -> httpx.Response:
        async with self._lock:
            for attempt in range(self._retries + 1):
                wait = self._next_request - monotonic()
                if wait > 15:
                    raise SourceError(f"Source requested a cooldown of up to {wait:.0f} more seconds")
                if wait > 0:
                    await asyncio.sleep(wait)
                self._next_request = monotonic() + self._interval
                try:
                    response = await self._client.get(url, params=params, headers={"Accept": accept})
                except httpx.TimeoutException:
                    error = "Source request timed out"
                except httpx.RequestError as exc:
                    error = f"Source connection failed ({type(exc).__name__})"
                else:
                    if response.is_success:
                        return response
                    error = f"Source returned HTTP {response.status_code}"
                    if response.status_code not in {429, 500, 502, 503, 504}:
                        raise SourceError(error)
                    wait = retry_after_seconds(response.headers.get("Retry-After"))
                    self._next_request = max(self._next_request, monotonic() + wait)
                if attempt == self._retries:
                    raise SourceError(error)
                self._next_request = max(self._next_request, monotonic() + 2**attempt)
        raise AssertionError("No source request attempted")
