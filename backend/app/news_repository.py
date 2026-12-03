from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy import (
    Column, Connection, Engine, ForeignKey, Integer, MetaData, String, Table, Text,
    RowMapping, UniqueConstraint, delete, func, insert, or_, select, update,
)
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .schemas import NewsDocument, NewsSource, SourceObservation
from .services.preprocessing import normalize_title

metadata = MetaData()


def observation_columns() -> list[Column]:
    return [
        Column("source", String, nullable=False),
        Column("title", Text, nullable=False),
        Column("url", Text, nullable=False),
        Column("canonical_url", Text, nullable=False, index=True),
        Column("publisher", Text),
        Column("published_at", String),
        Column("source_seen_at", String),
        Column("collected_at", String, nullable=False),
    ]


articles = Table(
    "articles", metadata,
    Column("id", String, primary_key=True, nullable=False),
    Column("ticker", String, nullable=False, index=True),
    Column("company", String, nullable=False),
    Column("description", Text),
    *observation_columns(),
)

observations = Table(
    "article_observations", metadata,
    Column("id", Integer, primary_key=True),
    Column("article_id", ForeignKey("articles.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("title_key", Text, nullable=False, index=True),
    *observation_columns(),
    UniqueConstraint("article_id", "source", "canonical_url", "title_key"),
)


def storage_values(document: SourceObservation, *, exclude: set[str]) -> dict:
    return {
        field: value.isoformat(timespec="microseconds") if isinstance(value, datetime) else value
        for field, value in document.model_dump(exclude=exclude, exclude_computed_fields=True).items()
    }


def title_matches(candidate: SourceObservation, incoming: SourceObservation) -> bool:
    candidate_date = candidate.published_at or candidate.source_seen_at
    incoming_date = incoming.published_at or incoming.source_seen_at
    if candidate_date is not None and incoming_date is not None:
        return abs(candidate_date - incoming_date) <= timedelta(days=1)
    return (
        candidate.source != incoming.source
        and bool(candidate.publisher and incoming.publisher)
        and candidate.publisher.casefold() == incoming.publisher.casefold()
    )


def matching_ids(connection: Connection, document: NewsDocument, title_key: str) -> set[str]:
    match = observations.c.canonical_url == document.canonical_url
    if len(title_key.split()) >= 5:
        match = or_(match, observations.c.title_key == title_key)
    candidates = connection.execute(
        select(observations).join(articles, observations.c.article_id == articles.c.id)
        .where(articles.c.ticker == document.ticker, match)
    ).mappings()
    return {
        row["article_id"] for row in candidates
        if row["canonical_url"] == document.canonical_url
        or title_matches(SourceObservation.model_validate(dict(row)), document)
    }


def article_quality(document: NewsDocument) -> tuple[bool, bool, bool, bool, bool]:
    return (
        document.sentiment_eligible,
        document.source != NewsSource.GOOGLE_NEWS,
        document.published_at is not None,
        document.description is not None,
        document.publisher is not None,
    )


def load_documents(connection: Connection, rows: Sequence[RowMapping]) -> list[NewsDocument]:
    if not rows:
        return []
    provenance: dict[str, list[SourceObservation]] = defaultdict(list)
    ids = [row["id"] for row in rows]
    evidence = connection.execute(
        select(observations).where(observations.c.article_id.in_(ids))
        .order_by(observations.c.collected_at, observations.c.id)
    ).mappings()
    for row in evidence:
        provenance[row["article_id"]].append(SourceObservation.model_validate(dict(row)))
    return [NewsDocument(**row, provenance=provenance[row["id"]]) for row in rows]


def save_documents(engine: Engine, documents: Sequence[NewsDocument]) -> tuple[list[NewsDocument], int]:
    if not documents:
        return [], 0
    seen: set[str] = set()
    created: set[str] = set()
    with engine.begin() as connection:
        # Reserve the writer before checking identities to keep concurrent requests idempotent.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        for document in documents:
            title_key = normalize_title(document.title)
            matches = matching_ids(connection, document, title_key)
            values = storage_values(document, exclude={"id", "provenance"})
            if matches:
                rows = connection.execute(
                    select(articles).where(articles.c.id.in_(matches))
                    .order_by(articles.c.collected_at, articles.c.id)
                ).mappings().all()
                # Preserve stable IDs from previous collection runs when a match bridges groups.
                current = next((row for row in rows if row["id"] not in created), rows[0])
                article_id = current["id"]
                retired = matches - {article_id}
                if retired:
                    connection.execute(
                        update(observations).where(observations.c.article_id.in_(retired))
                        .values(article_id=article_id)
                    )
                    connection.execute(delete(articles).where(articles.c.id.in_(retired)))
                    created.difference_update(retired)
                    seen.difference_update(retired)
                representatives = [NewsDocument.model_validate(dict(row)) for row in rows]
                best = max([*representatives, document], key=article_quality)
                if best.id != article_id or best is document:
                    values = storage_values(best, exclude={"id", "provenance", "collected_at"})
                    connection.execute(update(articles).where(articles.c.id == article_id).values(**values))
            else:
                article_id = document.id
                connection.execute(insert(articles).values(id=article_id, **values))
                created.add(article_id)

            evidence = storage_values(
                document, exclude={"id", "provenance", "ticker", "company", "description"}
            )
            observation_insert = sqlite_insert(observations).values(
                article_id=article_id, title_key=title_key, **evidence,
            )
            connection.execute(observation_insert.on_conflict_do_update(
                index_elements=["article_id", "source", "canonical_url", "title_key"],
                set_={
                    key: func.coalesce(observations.c[key], observation_insert.excluded[key])
                    for key in ("publisher", "published_at", "source_seen_at")
                },
            ))
            seen.add(article_id)
        rows = connection.execute(
            select(articles).where(articles.c.id.in_(seen)).order_by(*news_order())
        ).mappings().all()
        return load_documents(connection, rows), len(created)


def news_order() -> tuple:
    return (
        func.coalesce(articles.c.published_at, articles.c.source_seen_at, articles.c.collected_at).desc(),
        articles.c.id,
    )


def list_news(
    engine: Engine, ticker: str, limit: int, offset: int, source: NewsSource | None
) -> tuple[list[NewsDocument], int]:
    filters = [articles.c.ticker == ticker]
    if source is not None:
        filters.append(select(observations.c.id).where(
            observations.c.article_id == articles.c.id, observations.c.source == source,
        ).exists())
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN")
        total = connection.execute(select(func.count()).select_from(articles).where(*filters)).scalar_one()
        rows = connection.execute(
            select(articles).where(*filters).order_by(*news_order()).limit(limit).offset(offset)
        ).mappings().all()
        return load_documents(connection, rows), total
