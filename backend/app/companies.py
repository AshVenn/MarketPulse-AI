from pydantic import BaseModel, Field, field_validator


class Company(BaseModel):
    ticker: str = Field(pattern=r"^[A-Z][A-Z0-9.-]{0,9}$")
    name: str = Field(min_length=1)
    aliases: tuple[str, ...] = ()
    product_aliases: tuple[str, ...] = ()
    context_terms: tuple[str, ...] = ()
    excluded_phrases: tuple[str, ...] = ()
    search_terms: tuple[str, ...] = Field(min_length=1)
    sec_cik: str | None = Field(default=None, pattern=r"^\d{10}$")

    @field_validator("aliases", "product_aliases", "context_terms", "excluded_phrases", "search_terms")
    @classmethod
    def normalize_terms(cls, terms: tuple[str, ...]) -> tuple[str, ...]:
        if any(not term.strip() or '"' in term for term in terms):
            raise ValueError("Company terms must be nonempty and must omit double quotes")
        return tuple(term.strip() for term in terms)


def default_companies() -> list[Company]:
    return [
        Company(
            ticker="NVDA", name="NVIDIA", aliases=("Nvidia Corporation",),
            search_terms=("NVIDIA",), sec_cik="0001045810",
        ),
        Company(
            ticker="AAPL", name="Apple",
            aliases=("Apple Inc", "Apple Computer"),
            product_aliases=("iPhone", "iPad", "MacBook", "AirPods"),
            context_terms=("iOS", "Tim Cook", "App Store"),
            excluded_phrases=("Apple pie", "Apple cider", "Apple juice", "Apple harvest", "Apple orchard",
                              "Apple grower", "Apple crop", "Apple shares recipes", "Candy apple"),
            search_terms=("AAPL", "Apple stock", "Apple earnings", "Apple shares", "Apple revenue",
                          "iPhone shipments"),
            sec_cik="0000320193",
        ),
        Company(
            ticker="MSFT", name="Microsoft", aliases=("Microsoft Corporation",),
            search_terms=("Microsoft", "MSFT"), sec_cik="0000789019",
        ),
        Company(
            ticker="TSLA", name="Tesla", aliases=("Tesla Inc", "Tesla Motors"),
            product_aliases=("Cybertruck", "Model 3", "Model Y"),
            context_terms=("Model 3", "Model Y", "EV", "Supercharger", "deliveries", "Elon Musk"),
            excluded_phrases=("Nikola Tesla", "Tesla coil", "Tesla unit", "Tesla museum"),
            search_terms=("Tesla", "TSLA", "Cybertruck"), sec_cik="0001318605",
        ),
        Company(
            ticker="AMZN", name="Amazon", aliases=("Amazon.com", "Amazon Web Services", "Amazon Prime"),
            context_terms=("AWS", "Prime Day", "e-commerce", "retail", "warehouse", "Kindle", "Andy Jassy"),
            excluded_phrases=("Amazon River", "Amazon rainforest", "Amazon basin", "Amazon jungle",
                              "Amazon forest", "Amazon fires", "Brazilian Amazon"),
            search_terms=("Amazon stock", "AMZN", "Amazon Web Services"), sec_cik="0001018724",
        ),
    ]


class CompanyRegistry:
    def __init__(self, companies: list[Company]) -> None:
        self._companies = {company.ticker: company for company in companies}
        if len(self._companies) != len(companies):
            raise ValueError("Company tickers must be unique")

    def list(self) -> list[Company]:
        return list(self._companies.values())

    def get(self, ticker: str) -> Company | None:
        return self._companies.get(ticker.strip().upper())
