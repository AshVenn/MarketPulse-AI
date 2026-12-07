from ..schemas import NewsSource
from .rss import disabled_source, parse_rss


class YahooFinanceCollector:
    source = NewsSource.YAHOO_FINANCE
    enabled = False
    endpoint = "https://feeds.finance.yahoo.com/rss/2.0/headline"

    def parse(self, payload, limit):
        return parse_rss(payload, self.source, limit)

    async def collect(self, company, options):
        return disabled_source(self.source, "Yahoo Finance disallows automated access on the feed host and the project has no prior permission")
