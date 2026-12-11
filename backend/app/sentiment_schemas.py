from datetime import date
from math import isclose
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from .schemas import NewsDocument

Label = Literal["positive", "negative", "neutral"]
AnalysisStatus = Literal["context_only", "unscored", "failed", "scored"]


class SentimentPrediction(BaseModel):
    document_id: str
    predicted_label: Label
    probability_positive: float = Field(ge=0, le=1)
    probability_negative: float = Field(ge=0, le=1)
    probability_neutral: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    sentiment_score: float = Field(ge=-1, le=1)
    model_name: str
    model_revision: str
    analyzed_at: AwareDatetime

    @model_validator(mode="after")
    def validate_probabilities(self) -> "SentimentPrediction":
        probabilities = dict(zip(("positive", "negative", "neutral"), (
            self.probability_positive, self.probability_negative, self.probability_neutral,
        )))
        if not isclose(sum(probabilities.values()), 1, abs_tol=1e-6):
            raise ValueError("Class probabilities must sum to one")
        if self.confidence != max(probabilities.values()) or probabilities[self.predicted_label] != self.confidence:
            raise ValueError("Confidence and label must match a maximum class probability")
        if not isclose(self.sentiment_score, self.probability_positive - self.probability_negative, abs_tol=1e-8):
            raise ValueError("Sentiment score must equal positive minus negative probability")
        return self


class SentimentDocument(BaseModel):
    document: NewsDocument
    status: AnalysisStatus
    prediction: SentimentPrediction | None = None
    error: str | None = None


class LabelCounts(BaseModel):
    positive: int = 0
    negative: int = 0
    neutral: int = 0


class LabelPercentages(BaseModel):
    positive: float
    negative: float
    neutral: float


class SentimentMetrics(BaseModel):
    total_documents: int
    eligible_documents: int
    scored_documents: int
    eligible_unscored_documents: int
    failed_documents: int
    context_only_documents: int
    label_counts: LabelCounts
    label_percentages: LabelPercentages | None
    mean_sentiment: float | None
    mean_confidence: float | None
    coverage: float | None


class SentimentSummary(SentimentMetrics):
    datasets: list[str] = Field(default_factory=list)
    ticker: str
    status: Literal["ok", "insufficient_data"]
    model_name: str
    model_revision: str
    first_published_date: date | None
    last_published_date: date | None
    insufficient_sample_warning: str | None
    by_source: dict[str, SentimentMetrics]
    by_publisher: dict[str, SentimentMetrics]
    by_publication_date: dict[date, SentimentMetrics]
    limitations: list[str]


class AnalysisFailure(BaseModel):
    document_id: str
    error: str


class ScoringResult(BaseModel):
    predictions: list[SentimentPrediction]
    skipped_cached: int
    skipped_context_only: int
    skipped_changed: int
    failures: list[AnalysisFailure]


class AnalysisResponse(ScoringResult):
    summary: SentimentSummary


class SentimentPage(BaseModel):
    ticker: str
    total: int
    limit: int
    offset: int
    documents: list[SentimentDocument]
