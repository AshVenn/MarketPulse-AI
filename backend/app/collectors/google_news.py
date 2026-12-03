from ..companies import Company
from ..schemas import NewsSource
from .base import CollectionOptions, CollectorResult
from .rss import disabled_source, parse_rss


class GoogleNewsCollector:
    source = NewsSource.GOOGLE_NEWS
    enabled = False
    endpoint = "https://news.google.com/rss/search"

    def parse(self, payload: bytes, limit: int) -> CollectorResult:
        return parse_rss(payload, self.source, limit)

    async def collect(self, company: Company, options: CollectionOptions) -> CollectorResult:
        return disabled_source(self.source, "Google News restricts this feed to personal feed readers and disallows automated access to the RSS path")
