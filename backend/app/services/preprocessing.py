import re
import unicodedata
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from ..companies import Company

TRACKING_PARAMETERS = {"fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "igshid", "_hsenc", "_hsmi"}
MARKET_TERMS = re.compile(
    r"\b(?:stocks?|shares?|earnings|revenues?|profits?|investors?|dividends?|guidance|valuation|"
    r"nasdaq|wall street|price targets?|net income|gross margins?|quarterly results|annual results)\b",
    re.I,
)
BUSINESS_TERMS = re.compile(
    r"\b(?:sales|production|orders|shipments|suppliers?|deliveries|tariffs?|antitrust|recalls?|"
    r"launch(?:es|ed)?|market share|export (?:restrictions|licen[cs]es)|investments?|acquisitions?|"
    r"mergers?|layoffs|manufacturing|supply chain)\b",
    re.I,
)
QUOTE_LABEL = re.compile(r"\b(?:stock (?:quote|chart)|share price history|real[- ]time quote)\b", re.I)


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.hidden = True
        if tag in {"br", "div", "li", "p", "td"}:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self.hidden = False
        if tag in {"div", "li", "p", "td"}:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def clean_html(value: str | None) -> str:
    if not value:
        return ""
    parser = TextExtractor()
    parser.feed(value)
    parser.close()
    return " ".join(unicodedata.normalize("NFKC", "".join(parser.parts)).split())


def normalize_title(title: str) -> str:
    return title.casefold().translate(str.maketrans("’‘“”–—", "''\"\"--")).strip(" .")


def canonicalize_url(url: str) -> str | None:
    try:
        parts = urlsplit(url.strip())
        host = parts.hostname
        if parts.scheme not in {"http", "https"} or not host or parts.username is not None:
            return None
        if re.search(r"[\s\\]", url.strip()):
            return None
        port = parts.port
    except ValueError:
        return None

    authority = f"[{host}]" if ":" in host else host
    if port is not None and (parts.scheme, port) not in {("http", 80), ("https", 443)}:
        authority = f"{authority}:{port}"
    query = [
        (name, value)
        for name, value in parse_qsl(parts.query, keep_blank_values=True)
        if not name.lower().startswith("utm_") and name.lower() not in TRACKING_PARAMETERS
    ]
    return urlunsplit((parts.scheme, authority, parts.path or "/", urlencode(query), ""))


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    value = value.strip()
    try:
        if re.fullmatch(r"\d{8}T\d{6}Z", value):
            return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        parsed = datetime.fromisoformat(value)
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
        except (ValueError, TypeError, OverflowError):
            return None
    return parsed.astimezone(UTC) if parsed.tzinfo is not None else None


def within_lookback(
    published_at: datetime | None, source_seen_at: datetime | None, now: datetime, days: int
) -> bool:
    timestamp = published_at or source_seen_at
    return timestamp is None or now - timedelta(days=days) <= timestamp <= now + timedelta(minutes=5)


def term_pattern(terms: tuple[str, ...]) -> str:
    return r"(?<!\w)(?:" + "|".join(re.escape(term) for term in terms) + r")(?!\w)"


def financial_headline(title: str) -> str | None:
    if len(re.findall(r"\b\w+\b", title)) < 5 or QUOTE_LABEL.search(title):
        return None
    if MARKET_TERMS.search(title) or BUSINESS_TERMS.search(title):
        return title
    return None


def is_relevant(company: Company, title: str, description: str | None) -> bool:
    # Evaluate each field independently so a list of unrelated headlines does not supply context.
    for text in (title, description or ""):
        if company.aliases and re.search(term_pattern(company.aliases), text, re.I):
            return True
        ticker = re.escape(company.ticker)
        if re.search(rf"(?:\$|\b(?:NASDAQ|NYSE)\s*:\s*){ticker}(?!\w)|\({ticker}\)", text):
            return True
        if len(company.ticker) >= 4 and re.match(rf"^{ticker}\s*:\s+", text) and financial_headline(text):
            return True
        if MARKET_TERMS.search(text) and re.search(term_pattern((company.ticker,)), text):
            return True
        if not (company.context_terms or company.product_aliases or company.excluded_phrases):
            if re.search(term_pattern((company.name,)), text, re.I):
                return True
            continue
        if company.excluded_phrases:
            text = re.sub(term_pattern(company.excluded_phrases), " ", text, flags=re.I)
        product = company.product_aliases and re.search(term_pattern(company.product_aliases), text, re.I)
        company_context = company.context_terms and re.search(term_pattern(company.context_terms), text, re.I)
        if re.search(term_pattern((company.name,)), text) and (
            MARKET_TERMS.search(text) or BUSINESS_TERMS.search(text) or company_context or product
        ):
            return True
        if product and financial_headline(text):
            return True
    return False
