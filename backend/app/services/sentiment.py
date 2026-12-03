import logging
from collections import Counter, defaultdict
from datetime import UTC, date, datetime
from statistics import mean

from sqlalchemy import Engine

from ..sentiment_repository import analysis_text, read_analysis, save_analysis
from ..sentiment_schemas import (
    AnalysisFailure, AnalysisResponse, LabelCounts, LabelPercentages, SentimentDocument,
    ScoringResult, SentimentMetrics, SentimentPrediction, SentimentSummary,
)
from .finbert import MODEL_NAME, FinBERT, ModelUnavailable

logger = logging.getLogger(__name__)


def metrics(documents: list[SentimentDocument]) -> SentimentMetrics:
    predictions = [record.prediction for record in documents if record.prediction is not None]
    states = Counter(record.status for record in documents)
    eligible = len(documents) - states["context_only"]
    labels = LabelCounts(**Counter(prediction.predicted_label for prediction in predictions))
    n = len(predictions)
    return SentimentMetrics(
        total_documents=len(documents), eligible_documents=eligible, scored_documents=n,
        eligible_unscored_documents=eligible - n, context_only_documents=states["context_only"],
        failed_documents=states["failed"], label_counts=labels,
        label_percentages=LabelPercentages(**{label: 100 * count / n for label, count in labels.model_dump().items()}) if n else None,
        mean_sentiment=mean(prediction.sentiment_score for prediction in predictions) if n else None,
        mean_confidence=mean(prediction.confidence for prediction in predictions) if n else None,
        coverage=n / eligible if eligible else None,
    )


def summarize(
    ticker: str, records: list[SentimentDocument], revision: str, min_sample: int,
) -> SentimentSummary:
    sources = defaultdict(list)
    publishers = defaultdict(list)
    dates = defaultdict(list)
    for record in records:
        document = record.document
        channels = {document.source.value, *(item.source.value for item in document.provenance)}
        for source in channels:
            sources[source].append(record)
        if document.publisher:
            publishers[document.publisher].append(record)
        if document.published_at:
            dates[document.published_at.date()].append(record)
    overall = metrics(records)
    n = overall.scored_documents
    return SentimentSummary(
        **overall.model_dump(), ticker=ticker, model_name=MODEL_NAME, model_revision=revision,
        status="ok" if n else "insufficient_data",
        first_published_date=min(dates, default=None), last_published_date=max(dates, default=None),
        insufficient_sample_warning=f"Only {n} scored documents. The presentation threshold is {min_sample}." if n < min_sample else None,
        by_source={source: metrics(group) for source, group in sorted(sources.items())},
        by_publisher={publisher: metrics(group) for publisher, group in sorted(publishers.items())},
        by_publication_date={day: metrics(group) for day, group in sorted(dates.items())},
        limitations=[
            "Model confidence does not guarantee prediction correctness.",
            "Headline sentiment and source coverage may differ from full-article sentiment or market opinion.",
            "A document counts once globally and once per provenance channel. Source groups can overlap.",
            "Publication-date groups omit documents without known publication dates.",
        ],
    )


class SentimentService:
    def __init__(self, engine: Engine, model: FinBERT, min_sample: int) -> None:
        self.engine = engine
        self.model = model
        self.min_sample = min_sample

    def records(self, ticker: str, date_from: date | None, date_to: date | None) -> list[SentimentDocument]:
        return read_analysis(self.engine, ticker, self.model.revision, self.model.max_tokens, date_from, date_to)

    def summary(self, ticker: str, date_from: date | None, date_to: date | None) -> SentimentSummary:
        return summarize(ticker, self.records(ticker, date_from, date_to), self.model.revision, self.min_sample)

    def analyze(self, ticker: str, date_from: date | None, date_to: date | None, force: bool) -> AnalysisResponse:
        result = self.score_records(ticker, self.records(ticker, date_from, date_to), force=force)
        return AnalysisResponse(**result.model_dump(), summary=self.summary(ticker, date_from, date_to))

    def score_records(self, ticker: str, records: list[SentimentDocument], *, force: bool = False) -> ScoringResult:
        inputs = {}
        skipped_cached = skipped_context_only = 0
        for record in records:
            text = analysis_text(record.document)
            if text is None:
                skipped_context_only += 1
            elif record.prediction is not None and not force:
                skipped_cached += 1
            else:
                inputs[record.document.id] = text

        items = list(inputs.items())
        outcomes: list[SentimentPrediction | AnalysisFailure] = []
        for start in range(0, len(items), self.model.batch_size):
            batch = items[start:start + self.model.batch_size]
            try:
                predictions = self.model.predict(batch)
                if [prediction.document_id for prediction in predictions] != [document_id for document_id, _ in batch]:
                    raise ValueError("Model outputs did not match the input documents")
            except ModelUnavailable:
                raise
            except Exception:
                logger.exception("FinBERT inference failed for %s", ticker)
                outcomes.extend(AnalysisFailure(document_id=document_id, error="Local FinBERT inference failed")
                                for document_id, _ in batch)
            else:
                outcomes.extend(predictions)

        predictions, failures, changed, raced = save_analysis(
            self.engine, inputs, outcomes, self.model.revision, self.model.max_tokens, datetime.now(UTC), force,
        )
        return ScoringResult(
            predictions=predictions, failures=failures, skipped_cached=skipped_cached + raced,
            skipped_context_only=skipped_context_only, skipped_changed=changed,
        )
