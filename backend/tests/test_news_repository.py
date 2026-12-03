from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from backend.app.collectors.base import RawArticle
from backend.app.companies import default_companies
from backend.app.database import initialize_database
from backend.app.news_repository import list_news, save_documents
from backend.app.schemas import NewsSource
from backend.app.services.collection import normalize_article

NOW = datetime(2026, 12, 3, 15, tzinfo=UTC)
TITLE = "NVIDIA announces quarterly results for its data center business"


def news(source, url, title=TITLE, published_at=NOW):
    raw = RawArticle(title, url, publisher="Example Paper", published_at=published_at.isoformat())
    return normalize_article(raw, default_companies()[0], source, NOW)


def test_exact_cross_source_duplicates_preserve_provenance_and_stable_id(tmp_path):
    database_path = tmp_path / "news.sqlite3"
    database = initialize_database(database_path)
    google = news(NewsSource.GOOGLE_NEWS, "https://news.google.test/rss/articles/opaque")
    gdelt = news(NewsSource.GDELT, "https://paper.test/story?utm_campaign=rss")
    exact = news(NewsSource.GDELT, "https://paper.test/story?gclid=foo")

    first, new_count = save_documents(database, [google, gdelt, exact])
    assert new_count == len(first) == 1
    assert first[0].canonical_url == "https://paper.test/story"
    assert first[0].id == google.id
    evidence = first[0].provenance
    assert [(item.source, item.url) for item in evidence] == [
        (NewsSource.GOOGLE_NEWS, google.url), (NewsSource.GDELT, gdelt.url),
    ]

    reopened = initialize_database(database_path)
    repeated, new_count = save_documents(reopened, [exact, google])
    assert new_count == 0
    assert repeated == first
    assert list_news(reopened, "NVDA", 10, 0, NewsSource.GOOGLE_NEWS) == (first, 1)
    assert list_news(reopened, "AAPL", 10, 0, None) == ([], 0)


def test_conservative_titles_preserve_similar_events_and_merges_transitive_matches(tmp_path):
    database = initialize_database(tmp_path / "news.sqlite3")
    first = news(NewsSource.GDELT, "https://paper.test/first")
    alternate_title = TITLE.replace("quarterly", "annual")
    second = news(NewsSource.GDELT, "https://paper.test/second", alternate_title)
    later = news(NewsSource.GDELT, "https://paper.test/later", TITLE, NOW + timedelta(days=5))
    assert save_documents(database, [first, second, later])[1] == 3

    bridge = news(NewsSource.YAHOO_FINANCE, first.url, alternate_title)
    documents, new_count = save_documents(database, [bridge])
    assert new_count == 0
    assert len(documents) == 1
    assert len(documents[0].provenance) == 3
    assert list_news(database, "NVDA", 10, 0, None)[1] == 2


def test_concurrent_repeated_collections_share_one_stored_article(tmp_path):
    database = initialize_database(tmp_path / "news.sqlite3")
    document = news(NewsSource.GDELT, "https://paper.test/shared")

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: save_documents(database, [document]), range(4)))

    assert sum(created for _, created in results) == 1
    assert all(docs[0].id == document.id for docs, _ in results)
    docs, total = list_news(database, "NVDA", 10, 0, None)
    assert total == len(docs) == len(docs[0].provenance) == 1


def test_sentiment_requires_a_substantive_headline_and_preserves_it_when_merging(tmp_path):
    database = initialize_database(tmp_path / "news.sqlite3")
    url = "https://example.test/disclosure"
    filing = news(NewsSource.SEC_EDGAR, url, "NVIDIA SEC Form 8-K earnings and sales update")
    headline = news(NewsSource.GDELT, url, "NVIDIA raises revenue outlook as chip shipments rise")
    symbol_page = news(NewsSource.GDELT, "https://example.test/quote", "NVIDIA stock quote and chart")
    general_news = news(NewsSource.GDELT, "https://example.test/demo", "NVIDIA shows a new robot on stage")
    assert all(doc.sentiment_text is None for doc in (filing, symbol_page, general_news))

    save_documents(database, [filing])
    merged, created = save_documents(database, [headline])
    assert created == 0
    assert merged[0].id == filing.id
    assert merged[0].sentiment_eligible
    assert merged[0].sentiment_text == headline.title
    assert len(merged[0].provenance) == 2
