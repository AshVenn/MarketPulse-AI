"""Validate and import historical headline metadata without running any models."""

import argparse
import csv
import re
from datetime import UTC, date, datetime
from hashlib import sha256
from pathlib import Path

from backend.app.companies import CompanyRegistry
from backend.app.config import Settings
from backend.app.database import initialize_database
from backend.app.news_repository import save_documents
from backend.app.schemas import HistoricalProvenance, NewsDocument, NewsSource
from backend.app.services.preprocessing import (
    canonicalize_url, clean_html, financial_headline, is_relevant, parse_timestamp,
)

COLUMNS = {"external_id", "ticker", "headline", "publisher", "published_at", "source_url", "dataset_name", "dataset_url"}


def publication(value):
    value = value.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value), None
        except ValueError:
            return None, None
    timestamp = parse_timestamp(value)
    return (timestamp.date(), timestamp) if timestamp else (None, None)


def matched_tickers(companies, title):
    return [company.ticker for company in companies if is_relevant(company, title, None)]


def normalize_row(row, companies, now):
    company = companies.get(row["ticker"])
    title = clean_html(row["headline"])
    article_url = row["source_url"].strip()
    url = canonicalize_url(article_url)
    published_date, timestamp = publication(row["published_at"])
    dataset_name = row["dataset_name"].strip()
    dataset_url = canonicalize_url(row["dataset_url"])
    external_id = row["external_id"].strip()
    if (not company or not url or not published_date or published_date > now.date()
            or (timestamp is not None and timestamp > now) or not dataset_name or not dataset_url or not external_id
            or not financial_headline(title) or matched_tickers(companies.list(), title) != [company.ticker]):
        return None
    key = f"historical_dataset\n{company.ticker}\n{url}"
    return NewsDocument(
        id=sha256(key.encode()).hexdigest(), ticker=company.ticker, company=company.name,
        source=NewsSource.HISTORICAL_DATASET, title=title, url=article_url, canonical_url=url,
        publisher=clean_html(row["publisher"]) or None, collected_at=now, published_at=timestamp,
        historical=HistoricalProvenance(dataset_name=dataset_name, dataset_url=dataset_url, external_id=external_id,
                                        publication_date=published_date),
    )


def import_file(path, settings, *, dry_run=False):
    now = datetime.now(UTC)
    companies = CompanyRegistry(settings.companies)
    documents = []
    rejected = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not COLUMNS.issubset(rows.fieldnames or []):
            raise ValueError(f"Missing columns: {', '.join(sorted(COLUMNS - set(rows.fieldnames or [])))}")
        for row in rows:
            document = normalize_row({key: row[key] or "" for key in COLUMNS}, companies, now)
            if document is None:
                rejected += 1
            else:
                documents.append(document)
    result = {"valid": len(documents), "rejected": rejected, "inserted": None, "duplicates": None}
    if not dry_run:
        documents.sort(key=lambda doc: (doc.historical.publication_date, doc.published_at or now, doc.id))
        engine = initialize_database(settings.database_path)
        try:
            _, inserted = save_documents(engine, documents)
        finally:
            engine.dispose()
        result.update(inserted=inserted, duplicates=len(documents) - inserted)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--database", type=Path, help="Target database (defaults to application settings)")
    parser.add_argument("--dry-run", action="store_true")
    options = parser.parse_args()
    settings = Settings(database_path=options.database) if options.database else Settings()
    print(import_file(options.file, settings, dry_run=options.dry_run))


if __name__ == "__main__":
    main()
