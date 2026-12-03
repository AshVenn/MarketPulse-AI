import feedparser

from ..companies import Company
from ..schemas import NewsSource, SourceReport
from ..services.preprocessing import canonicalize_url
from .base import CollectionOptions, CollectorResult, RawArticle, SourceError, parsed_result


def parse_rss(payload: bytes, source: NewsSource, limit: int) -> CollectorResult:
    feed = feedparser.parse(payload)
    if not feed.version or (feed.bozo and not feed.entries):
        raise SourceError("Source response is not a usable RSS or Atom feed")
    entries = feed.entries[:limit]
    articles = []
    for entry in entries:
        title, url = entry.get("title"), entry.get("link")
        if not title or not url or not canonicalize_url(url):
            continue
        publisher = entry.get("source", {}).get("title")
        description = entry.get("summary")
        if source == NewsSource.GOOGLE_NEWS:
            # The Google summary contains a related-story list rather than article text.
            description = None
            if publisher and title.casefold().endswith(f" - {publisher.casefold()}"):
                title = title[: -(len(publisher) + 3)]
        articles.append(RawArticle(title=title, url=url, publisher=publisher,
                                   description=description, published_at=entry.get("published")))
    result = parsed_result(source, articles, len(entries))
    if feed.bozo and articles:
        result.report.status = "partial"
        result.report.error = "RSS parser recovered entries from a malformed feed"
    return result


def disabled_source(source: NewsSource, reason: str) -> CollectorResult:
    return CollectorResult(SourceReport(source=source, status="disabled", error=reason))
