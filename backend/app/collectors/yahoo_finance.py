from ..companies import Company
from ..schemas import NewsSource
from .base import CollectionOptions, CollectorResult
from .rss import disabled_source, parse_rss


class YahooFinanceCollector:
    source = NewsSource.YAHOO_FINANCE
    enabled = False
    endpoint = "https://feeds.finance.yahoo.com/rss/2.0/headline"

    def parse(self, payload: bytes, limit: int) -> CollectorResult:
        return parse_rss(payload, self.source, limit)

    async def collect(self, company: Company, options: CollectionOptions) -> CollectorResult:
        return disabled_source(self.source, "Yahoo Finance disallows automated access on the feed host and the project has no prior permission")
