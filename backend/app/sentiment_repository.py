from hashlib import sha256

from sqlalchemy import Column, Float, ForeignKey, Integer, String, Table, select
from sqlalchemy.dialects.sqlite import insert

from .news_repository import articles, historical_metadata, load_documents, metadata, news_order
from .schemas import NewsDocument, NewsSource
from .sentiment_schemas import AnalysisFailure, SentimentDocument, SentimentPrediction
from .services.finbert import MODEL_NAME

attempts = Table(
    "sentiment_predictions", metadata,
    Column("document_id", ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True),
    Column("model_name", String, primary_key=True),
    Column("model_revision", String, primary_key=True),
    Column("text_hash", String, primary_key=True),
    Column("max_tokens", Integer, nullable=False),
    Column("analyzed_at", String, nullable=False),
    Column("predicted_label", String),
    Column("probability_positive", Float),
    Column("probability_negative", Float),
    Column("probability_neutral", Float),
    Column("confidence", Float),
    Column("sentiment_score", Float),
    Column("error", String),
)


def analysis_text(document):
    """Select the exact text to score. SEC records provide context."""
    if document.source == NewsSource.SEC_EDGAR or not document.sentiment_eligible:
        return None
    text = document.sentiment_text
    return text if text and text.strip() else None


def hash_text(text):
    return sha256(text.encode("utf-8")).hexdigest()


def read_analysis(
    engine, ticker, revision, max_tokens,
    date_from, date_to, *, historical=False,
):
    statement = select(articles).where(articles.c.ticker == ticker)
    if historical:
        statement = statement.join(historical_metadata).where(articles.c.source == NewsSource.HISTORICAL_DATASET)
        if date_from is not None:
            statement = statement.where(historical_metadata.c.publication_date >= date_from.isoformat())
        if date_to is not None:
            statement = statement.where(historical_metadata.c.publication_date <= date_to.isoformat())
        statement = statement.order_by(historical_metadata.c.publication_date.desc(), articles.c.published_at.desc())
    else:
        statement = statement.where(articles.c.source != NewsSource.HISTORICAL_DATASET)
    if date_from is not None and not historical:
        statement = statement.where(articles.c.published_at >= date_from.isoformat())
    if date_to is not None and not historical:
        statement = statement.where(articles.c.published_at <= f"{date_to.isoformat()}T23:59:59.999999+00:00")
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN")
        rows = connection.execute(statement.order_by(*news_order())).mappings().all()
        documents = load_documents(connection, rows)
        stored = connection.execute(select(attempts).join(articles).where(
            articles.c.ticker == ticker, attempts.c.model_name == MODEL_NAME,
            attempts.c.model_revision == revision, attempts.c.max_tokens == max_tokens,
        )).mappings()
        outcomes = {(row["document_id"], row["text_hash"]): row for row in stored}

    results = []
    for document in documents:
        text = analysis_text(document)
        if text is None:
            results.append(SentimentDocument(document=document, status="context_only"))
            continue
        outcome = outcomes.get((document.id, hash_text(text)))
        if outcome is None:
            results.append(SentimentDocument(document=document, status="unscored"))
        elif outcome["error"] is not None:
            results.append(SentimentDocument(document=document, status="failed", error=outcome["error"]))
        else:
            prediction = SentimentPrediction.model_validate(dict(outcome))
            results.append(SentimentDocument(document=document, status="scored", prediction=prediction))
    return results


def save_analysis(
    engine, inputs, outcomes,
    revision, max_tokens, analyzed_at, force,
):
    predictions, failures = [], []
    changed = cached = 0
    if not outcomes:
        return predictions, failures, changed, cached
    with engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        rows = connection.execute(select(articles).where(articles.c.id.in_(inputs))).mappings()
        current = {row["id"]: analysis_text(NewsDocument.model_validate(dict(row))) for row in rows}
        for outcome in outcomes:
            document_id = outcome.document_id
            if current.get(document_id) != inputs[document_id]:
                changed += 1
                continue
            values = dict.fromkeys(("predicted_label", "probability_positive", "probability_negative",
                                    "probability_neutral", "confidence", "sentiment_score", "error"))
            values.update(document_id=document_id, model_name=MODEL_NAME, model_revision=revision,
                          max_tokens=max_tokens, text_hash=hash_text(inputs[document_id]),
                          analyzed_at=analyzed_at.isoformat())
            if isinstance(outcome, SentimentPrediction):
                values.update(outcome.model_dump(mode="json"))
            else:
                values["error"] = outcome.error

            statement = insert(attempts).values(**values)
            update_allowed = (attempts.c.error.is_not(None) | (attempts.c.max_tokens != max_tokens))
            if force and isinstance(outcome, SentimentPrediction):
                update_allowed = True
            written = connection.execute(statement.on_conflict_do_update(
                index_elements=list(attempts.primary_key.columns),
                set_={key: statement.excluded[key] for key in values if key not in attempts.primary_key.columns},
                where=update_allowed,
            )).rowcount
            if isinstance(outcome, AnalysisFailure):
                failures.append(outcome)
            elif written:
                predictions.append(outcome)
            else:
                cached += 1
    return predictions, failures, changed, cached
