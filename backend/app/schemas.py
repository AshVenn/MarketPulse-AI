from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, computed_field, field_validator

from .services.preprocessing import financial_headline


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class NewsSource(StrEnum):
    GOOGLE_NEWS = "google_news"
    YAHOO_FINANCE = "yahoo_finance"
    GDELT = "gdelt"
    SEC_EDGAR = "sec_edgar"
    HISTORICAL_DATASET = "historical_dataset"


class HistoricalProvenance(BaseModel):
    dataset_name: str
    dataset_url: str
    external_id: str
    publication_date: date


class SourceObservation(BaseModel):
    source: NewsSource
    title: str
    url: str
    canonical_url: str
    publisher: str | None = None
    published_at: AwareDatetime | None = None
    source_seen_at: AwareDatetime | None = None
    collected_at: AwareDatetime

    @field_validator("published_at", "source_seen_at", "collected_at")
    @classmethod
    def to_utc(cls, value) -> datetime | None:
        return value.astimezone(UTC) if value is not None else None


class NewsDocument(SourceObservation):
    id: str
    ticker: str
    company: str
    description: str | None = None
    provenance: list[SourceObservation] = Field(default_factory=list)
    historical: HistoricalProvenance | None = None

    @property
    def publication_date(self):
        if self.historical:
            return self.historical.publication_date
        return self.published_at.date() if self.published_at else None

    @computed_field(description="Screened headline for future sentiment scoring. Null for contextual records.")
    @property
    def sentiment_text(self) -> str | None:
        if self.source == NewsSource.SEC_EDGAR:
            return None
        return financial_headline(self.title)

    @computed_field
    @property
    def sentiment_eligible(self) -> bool:
        return self.sentiment_text is not None


class SourceReport(BaseModel):
    source: NewsSource
    status: Literal["ok", "empty", "partial", "error", "disabled"]
    retrieved: int = 0
    malformed: int = 0
    error: str | None = None
    http_status: int | None = None
    retry_after_seconds: float | None = None


class CollectionStats(BaseModel):
    total_retrieved: int
    retrieved_by_source: dict[NewsSource, int]
    failed_sources: list[NewsSource]
    malformed_removed: int
    irrelevant_removed: int
    outside_lookback_removed: int
    duplicates_removed: int
    unique_count: int
    new_count: int
    duration_ms: int


class CollectionResponse(BaseModel):
    ticker: str
    lookback_days: int
    limit_per_source: int
    sources: list[SourceReport]
    stats: CollectionStats
    documents: list[NewsDocument]


class NewsPage(BaseModel):
    ticker: str
    limit: int
    offset: int
    total: int
    documents: list[NewsDocument]
