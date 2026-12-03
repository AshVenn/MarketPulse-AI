from datetime import UTC, datetime

import pytest

from backend.app.companies import Company, CompanyRegistry, default_companies
from backend.app.services.preprocessing import (
    canonicalize_url, clean_html, is_relevant, normalize_title, parse_timestamp, within_lookback,
)


def test_company_registry_can_be_configured_and_rejects_duplicate_tickers():
    defaults = default_companies()
    registry = CompanyRegistry(defaults)
    assert [company.ticker for company in registry.list()] == ["NVDA", "AAPL", "MSFT", "TSLA", "AMZN"]
    assert registry.get(" nvda ").name == "NVIDIA"
    assert registry.get("missing") is None
    custom = Company(ticker="TEST", name="Test Holdings", search_terms=("Test Holdings",))
    assert CompanyRegistry([custom]).get("test") == custom
    with pytest.raises(ValueError, match="tickers must be unique"):
        CompanyRegistry([defaults[0], defaults[0]])


@pytest.mark.parametrize("ticker,headline,expected", [
    ("NVDA", "Nvidia expands data-center production", True),
    ("AAPL", "Apple will increase iPhone production", True),
    ("AAPL", "iPhone shipments jump in the fourth quarter", True),
    ("AAPL", "Tips for changing your iPhone settings", False),
    ("AAPL", "AAPL: New supplier deal could expand production", True),
    ("AAPL", "AAPL: Annual photography challenge opens today", False),
    ("AAPL", "Family bakery sets apple pie sales record", False),
    ("AAPL", "Apple orchard investors brace for frost", False),
    ("AMZN", "Amazon rainforest fund attracts investors", False),
    ("AMZN", "Amazon Web Services expands its cloud footprint", True),
    ("TSLA", "Nikola Tesla museum reports record revenue", False),
    ("TSLA", "Electric vehicle sales climb while $TSLA falls", True),
    ("MSFT", "New msft code guide released", False),
    ("MSFT", "Shares of MSFT rose", True),
    ("NVDA", "Shares of NVDAA rose", False),
])
def test_relevance_does_not_treat_ambiguous_names_or_ticker_substrings_as_matches(ticker, headline, expected):
    company = CompanyRegistry(default_companies()).get(ticker)
    assert is_relevant(company, headline, None) is expected


def test_html_and_title_cleaning():
    raw = "<p> Nvidia&nbsp; &amp; <b>Apple</b></p><div>News<br> now</div><script>ignore me</script>"
    assert clean_html(raw) == "Nvidia & Apple News now"
    assert normalize_title("NVIDIA’s Earnings — A Preview.") == "nvidia's earnings - a preview"
    assert clean_html(None) == ""


def test_canonical_urls_remove_known_tracking_and_preserve_meaningful_parameters():
    assert canonicalize_url("https://NEWS.example:443/a?utm_medium=rss&id=7&gclid=x&part=#comments") == "https://news.example/a?id=7&part="
    assert canonicalize_url("https://news.example/a?id=6") != canonicalize_url("https://news.example/a?id=7")
    assert canonicalize_url("https://user@news.example/a") is None
    assert canonicalize_url("javascript:alert(1)") is None
    assert canonicalize_url("https://news.example:abc/a") is None


def test_timestamp_formats_utc_and_unknown_dates():
    expected = datetime(2026, 12, 2, 20, 30, tzinfo=UTC)
    assert parse_timestamp("Wed, 02 Dec 2026 15:30:00 -0500") == expected
    assert parse_timestamp("2026-12-02T21:30:00+01:00") == expected
    assert parse_timestamp("20261202T203000Z") == expected
    for value in (None, "not a date", "2026-12-02", "2026-12-02T20:30:00"):
        assert parse_timestamp(value) is None
    assert within_lookback(None, None, expected, 7)
    assert not within_lookback(None, datetime(2026, 11, 1, tzinfo=UTC), expected, 7)
