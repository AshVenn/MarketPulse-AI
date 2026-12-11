"""Measure a small, approved RSS sample against the read-only Phase 7 GDELT archive."""

import argparse
from contextlib import closing
from datetime import UTC, datetime, timedelta
from time import perf_counter, sleep
from types import SimpleNamespace
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import feedparser
import httpx

from backend.app.companies import default_companies
from backend.app.news_repository import title_matches
from backend.app.services.preprocessing import (
    canonicalize_url, clean_html, financial_headline, is_relevant, normalize_title, parse_timestamp, within_lookback,
)

from .common import DATABASE, ROOT, read_json, readonly, write_csv, write_json

OUTPUT = ROOT / "data/phase7-2-verification"
USER_AGENT = "MarketPulseAI/0.1 (local academic RSS feasibility)"
DAYS = 14
MAX_BYTES = 2_000_000
FEEDS = {
    "nvidia": ("NVIDIA", "https://nvidianews.nvidia.com/cats/press_release.xml"),
    "doj": ("U.S. DOJ Antitrust Division",
            "https://www.justice.gov/news/rss?field_component=376&require_all=0&search_api_language=en"
            "&show_public_archived=0&type%5B0%5D=image_gallery&type%5B1%5D=press_release"
            "&type%5B2%5D=speech&type%5B3%5D=youtube_video"),
    "ftc": ("U.S. Federal Trade Commission", "https://www.ftc.gov/feeds/press-release-competition.xml"),
    "sec": ("U.S. Securities and Exchange Commission", "https://www.sec.gov/rss/news/press.xml"),
}


def fetch(client, key, url):
    started = perf_counter()
    result = fetch_result(client, key, url)
    result["duration_seconds"] = round(perf_counter() - started, 4)
    return result


def fetch_result(client, key, url):
    result = {"http_status": None, "retrieved": None}
    try:
        if key == "nvidia":
            # Issuer-published RSS and local internal use were reviewed. Check the separate feed host's robots file.
            robots = client.get("https://nvidianews.nvidia.com/robots.txt")
            result["robots_status"] = robots.status_code
            if robots.is_success:
                rules = RobotFileParser()
                rules.parse(robots.text.splitlines())
                if not rules.can_fetch(USER_AGENT, url):
                    return {**result, "error": "Feed host robots rules disallow this path."}
                if delay := rules.crawl_delay("*"):
                    sleep(delay)
            elif robots.status_code not in {404, 410}:
                return {**result, "error": "Feed host robots policy could not be verified."}
        feed_started = perf_counter()
        with client.stream("GET", url) as response:
            result.update(http_status=response.status_code, content_type=response.headers.get("content-type"),
                          location=response.headers.get("location"), retry_after=response.headers.get("retry-after"))
            if not response.is_success:
                return {**result, "error": f"HTTP {response.status_code}; stopped without retry or redirect."}
            payload = bytearray()
            for chunk in response.iter_bytes():
                payload.extend(chunk)
                if len(payload) > MAX_BYTES or perf_counter() - feed_started > 15:
                    return {**result, "error": "Response exceeded the byte or elapsed-time budget."}
        (OUTPUT / f"{key}.xml").write_bytes(payload)
        feed = feedparser.parse(bytes(payload))
        result.update(feed_version=feed.version, channel_title=feed.feed.get("title"), bozo=bool(feed.bozo))
        if not feed.version or (feed.bozo and not feed.entries):
            return {**result, "error": "Response did not contain a usable RSS or Atom feed."}
        return {**result, "retrieved": len(feed.entries)}
    except httpx.HTTPError as error:
        return {**result, "error": f"{type(error).__name__}: {error}"}


def entries(key, publisher, url, now):
    feed = feedparser.parse((OUTPUT / f"{key}.xml").read_bytes())
    rows = []
    for entry in feed.entries:
        title = clean_html(entry.get("title"))
        description = clean_html(entry.get("summary"))
        raw_url = entry.get("link", "")
        canonical = canonicalize_url(raw_url)
        stamp = entry.get("published")
        published = parse_timestamp(stamp)
        # Use the publisher-issued article link; exclude feedburner links, media and third-party items.
        host = urlsplit(canonical).hostname if canonical else None
        permitted_domain = urlsplit(url).hostname.split(".", 1)[1]
        kind = urlsplit(canonical).path if canonical else ""
        original_link = bool(host and (host == permitted_domain or host.endswith("." + permitted_domain))
                             and not kind.startswith(("/opa/video", "/opa/gallery")))
        rows.append({
            "source": key, "title": title, "url": raw_url, "canonical_url": canonical,
            "publisher": publisher, "entry_publisher": entry.get("source", {}).get("title") or entry.get("author"),
            "publisher_basis": "official issuer or agency feed and matching link domain" if original_link else None,
            "published_raw": stamp, "published_at": published.isoformat() if published else None,
            "within_lookback": bool(published and within_lookback(published, None, now, DAYS)),
            "original_link": original_link,
            "relevant_tickers": [company.ticker for company in default_companies() if is_relevant(company, title, description)],
            "eligible_headline": bool(financial_headline(title)),
        })
    return rows


def same_document(first, second):
    if first["canonical_url"] == second["canonical_url"]:
        return True
    title = normalize_title(first["title"])
    if len(title.split()) < 5 or title != normalize_title(second["title"]):
        return False
    left, right = (SimpleNamespace(
        published_at=parse_timestamp(row["published_at"]), source_seen_at=parse_timestamp(row.get("source_seen_at")),
        publisher=row["publisher"], source=row["source"],
    ) for row in (first, second))
    return title_matches(left, right)


def compare(exchange, now):
    with closing(readonly(DATABASE)) as db:
        from sqlite3 import Row

        db.row_factory = Row
        stored = [dict(row) for row in db.execute(
            """SELECT a.ticker, o.* FROM article_observations o
               JOIN articles a ON a.id = o.article_id WHERE o.source = 'gdelt'"""
        )]
    source_rows = {key: entries(key, publisher, url, now) for key, (publisher, url) in FEEDS.items()
                   if exchange["feeds"][key].get("retrieved") is not None}
    comparison, combined = [], []
    seen_counts = {"gdelt": len(stored), "database": DATABASE.relative_to(ROOT).as_posix()}
    for key, rows in source_rows.items():
        exchange["feeds"][key].update(valid_publication_timestamps=sum(bool(r["published_at"]) for r in rows),
                                      usable_original_links=sum(r["original_link"] for r in rows),
                                      dated_in_lookback=sum(r["within_lookback"] for r in rows))
    for company in default_companies():
        ticker = company.ticker
        archive = [row for row in stored if row["ticker"] == ticker]
        existing = set()
        for row in archive:
            timestamp = next((parsed for field in ("published_at", "source_seen_at", "collected_at")
                              if (parsed := parse_timestamp(row[field]))), None)
            if timestamp and now - timedelta(days=DAYS) <= timestamp <= now and financial_headline(row["title"]):
                existing.add(row["article_id"])
        across = []
        for key in FEEDS:
            if key not in source_rows:
                continue
            relevant = [r for r in source_rows[key] if r["within_lookback"] and ticker in r["relevant_tickers"]]
            unique = []
            for row in relevant:
                if (row["original_link"] and row["eligible_headline"]
                        and not any(same_document(row, item) for item in unique)):
                    unique.append(row)
            overlap = [row for row in unique if any(same_document(row, item) for item in archive)]
            for row in unique:
                if row not in overlap and not any(same_document(row, item) for item in across):
                    across.append(row)
            comparison.append({"source": key, "ticker": ticker, "relevant_in_window": len(relevant),
                               "unique_eligible": len(unique), "overlap_with_archived_gdelt": len(overlap),
                               "net_new_vs_archive": len(unique) - len(overlap)})
        combined.append({"ticker": ticker, "archived_eligible_gdelt_in_window": len(existing),
                         "unique_eligible_rss_net_new": len(across), "combined_net_new_scenario": len(existing) + len(across)})
    fields = ["source", "ticker", "relevant_in_window", "unique_eligible", "overlap_with_archived_gdelt", "net_new_vs_archive"]
    write_csv(OUTPUT / "company_counts.csv", comparison, fields)
    write_csv(OUTPUT / "combined_counts.csv", combined)
    write_json(OUTPUT / "entries.json", source_rows)
    write_json(OUTPUT / "measurements.json", {**exchange, "gdelt_archive": seen_counts, "combined": combined})
    print({"feeds": exchange["feeds"], "combined": combined})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", help="Make the bounded requests once; default reads saved data.")
    args = parser.parse_args()
    raw = OUTPUT / "requests.json"
    if args.measure:
        if raw.exists():
            raise SystemExit("The single measurement is already recorded. Run without --measure to review it.")
        OUTPUT.mkdir(parents=True, exist_ok=True)
        exchange = {"reference_utc": datetime.now(UTC).isoformat(), "lookback_days": DAYS, "feeds": {}}
        write_json(raw, exchange)
        with httpx.Client(timeout=httpx.Timeout(10, connect=5), follow_redirects=False,
                          headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml, text/xml"}) as client:
            for key, (publisher, url) in FEEDS.items():
                result = fetch(client, key, url)
                exchange["feeds"][key] = {"publisher": publisher, "url": url, **result}
                write_json(raw, exchange)
    exchange = read_json(raw)
    compare(exchange, datetime.fromisoformat(exchange["reference_utc"]))


if __name__ == "__main__":
    main()
