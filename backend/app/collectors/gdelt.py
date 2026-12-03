import re

from ..companies import Company
from ..schemas import NewsSource
from ..services.preprocessing import canonicalize_url
from .base import CollectionOptions, CollectorResult, RawArticle, SourceError, SourceHttpClient, parsed_result


class GdeltCollector:
    source = NewsSource.GDELT
    enabled = True
    endpoint = "https://api.gdeltproject.org/api/v2/doc/doc"

    def __init__(self, http: SourceHttpClient) -> None:
        self._http = http

    async def collect(self, company: Company, options: CollectionOptions) -> CollectorResult:
        terms = [term if re.fullmatch(r"[\w.-]+", term) else f'"{term}"' for term in company.search_terms]
        query = f"({' OR '.join(terms)})" if len(terms) > 1 else terms[0]
        response = await self._http.get(self.endpoint, {
            "query": f"{query} sourcelang:english",
            "mode": "artlist",
            "format": "json",
            "timespan": f"{options.lookback_days}d",
            "maxrecords": str(options.limit),
            "sort": options.gdelt_sort,
        }, "application/json", stop_on_rate_limit=options.stop_on_rate_limit)
        try:
            data = response.json()
        except ValueError as exc:
            if response.text.strip().rstrip(".").lower() == "no articles found":
                return parsed_result(self.source, [], 0)
            raise SourceError("GDELT returned an invalid JSON response") from exc
        return self.parse(data, options.limit)

    def parse(self, data: object, limit: int) -> CollectorResult:
        if data == {}:
            return parsed_result(self.source, [], 0)
        if not isinstance(data, dict) or not isinstance(data.get("articles"), list):
            raise SourceError("GDELT response is missing the articles array")
        entries = data["articles"][:limit]
        articles = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            title, url = entry.get("title"), entry.get("url")
            if not isinstance(title, str) or not title.strip() or not isinstance(url, str) or not canonicalize_url(url):
                continue
            publisher = entry.get("domain")
            seen = entry.get("seendate")
            articles.append(RawArticle(title=title, url=url,
                                       publisher=publisher if isinstance(publisher, str) else None,
                                       source_seen_at=seen if isinstance(seen, str) else None))
        return parsed_result(self.source, articles, len(entries))

