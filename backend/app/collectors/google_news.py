from ..schemas import NewsSource
from .rss import disabled_source, parse_rss


class GoogleNewsCollector:
    source = NewsSource.GOOGLE_NEWS
    enabled = False
    endpoint = "https://news.google.com/rss/search"

    def parse(self, payload, limit):
        return parse_rss(payload, self.source, limit)

    async def collect(self, company, options):
        return disabled_source(self.source, "Google News restricts this feed to personal feed readers and disallows automated access to the RSS path")
