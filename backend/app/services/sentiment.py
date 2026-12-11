import logging
from collections import Counter, defaultdict
from datetime import UTC, datetime
from statistics import mean


from ..sentiment_repository import analysis_text, read_analysis, save_analysis
from ..sentiment_schemas import AnalysisFailure, AnalysisResponse, LabelCounts, LabelPercentages, ScoringResult, SentimentMetrics, SentimentSummary
from .finbert import MODEL_NAME, ModelUnavailable

logger = logging.getLogger(__name__)


def metrics(documents):
    """Average the scored documents and measure coverage of eligible documents."""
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
    ticker, records, revision, min_sample,
):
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
        if document.publication_date:
            dates[document.publication_date].append(record)
    overall = metrics(records)
    n = overall.scored_documents
    return SentimentSummary(
        **overall.model_dump(), ticker=ticker, model_name=MODEL_NAME, model_revision=revision,
        status="ok" if n else "insufficient_data",
        datasets=sorted({record.document.historical.dataset_name for record in records if record.document.historical}),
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
    def __init__(self, engine, model, min_sample):
        self.engine = engine
        self.model = model
        self.min_sample = min_sample

    def records(self, ticker, date_from, date_to, *, historical=False):
        return read_analysis(self.engine, ticker, self.model.revision, self.model.max_tokens, date_from, date_to,
                             historical=historical)

    def summary(self, ticker, date_from, date_to, *, historical=False):
        return summarize(ticker, self.records(ticker, date_from, date_to, historical=historical),
                         self.model.revision, self.min_sample)

    def analyze(self, ticker, date_from, date_to, force, *, historical=False):
        result = self.score_records(ticker, self.records(ticker, date_from, date_to, historical=historical), force=force)
        return AnalysisResponse(**result.model_dump(), summary=self.summary(ticker, date_from, date_to, historical=historical))

    def score_records(self, ticker, records, *, force=False):
        inputs = {}
        skipped_cached = skipped_context_only = 0
        for record in records:
            text = analysis_text(record.document)
            if text is None:
                skipped_context_only += 1
            elif record.prediction is not None and not force:
                # The repository already checks the text, model revision, and token limit.
                skipped_cached += 1
            else:
                inputs[record.document.id] = text

        items = list(inputs.items())
        outcomes = []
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
