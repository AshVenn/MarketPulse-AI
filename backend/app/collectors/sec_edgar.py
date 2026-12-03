import re

from ..companies import Company
from ..schemas import NewsSource, SourceReport
from .base import CollectionOptions, CollectorResult, RawArticle, SourceError, SourceHttpClient, parsed_result

FORMS = {"8-K", "8-K/A", "10-Q", "10-Q/A", "10-K", "10-K/A", "6-K", "6-K/A", "20-F", "20-F/A"}


class SecEdgarCollector:
    source = NewsSource.SEC_EDGAR
    enabled = True
    endpoint = "https://data.sec.gov/submissions"

    def __init__(self, http: SourceHttpClient) -> None:
        self._http = http

    async def collect(self, company: Company, options: CollectionOptions) -> CollectorResult:
        if company.sec_cik is None:
            return CollectorResult(SourceReport(source=self.source, status="disabled", error="Company has no SEC CIK"))
        response = await self._http.get(f"{self.endpoint}/CIK{company.sec_cik}.json", {}, "application/json",
                                        stop_on_rate_limit=options.stop_on_rate_limit)
        try:
            data = response.json()
        except ValueError as exc:
            raise SourceError("SEC EDGAR returned an invalid JSON response") from exc
        return self.parse(data, company, options.limit)

    def parse(self, data: object, company: Company, limit: int) -> CollectorResult:
        if not isinstance(data, dict) or str(data.get("cik", "")).zfill(10) != company.sec_cik:
            raise SourceError("SEC EDGAR response is missing the requested CIK")
        filings = data.get("filings")
        recent = filings.get("recent") if isinstance(filings, dict) else None
        required = ("form", "accessionNumber")
        if not isinstance(recent, dict) or any(not isinstance(recent.get(key), list) for key in required):
            raise SourceError("SEC EDGAR response is missing recent filings")
        dates = recent.get("acceptanceDateTime")
        numbers = recent["accessionNumber"]
        publisher = data.get("name")
        articles = []
        retrieved = 0
        for index, form in enumerate(recent["form"]):
            if not isinstance(form, str) or form not in FORMS:
                continue
            if retrieved >= limit:
                break
            retrieved += 1
            accession = numbers[index] if index < len(numbers) else None
            if not isinstance(accession, str) or not re.fullmatch(r"\d{10}-\d{2}-\d{6}", accession):
                continue
            accepted = dates[index] if isinstance(dates, list) and index < len(dates) else None
            directory = f"https://www.sec.gov/Archives/edgar/data/{int(company.sec_cik)}/{accession.replace('-', '')}"
            articles.append(RawArticle(
                title=f"{company.name} ({company.ticker}) — SEC Form {form} ({accession})",
                url=f"{directory}/{accession}-index.htm",
                publisher=publisher if isinstance(publisher, str) else None,
                published_at=accepted if isinstance(accepted, str) else None,
            ))
        return parsed_result(self.source, articles, retrieved)
