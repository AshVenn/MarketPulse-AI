"""Prepare a small headline-only snapshot from pinned Webz.io weekly archives."""

import csv
import json
from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote, urlsplit
from zipfile import ZipFile

import httpx

from backend.app.companies import default_companies
from backend.app.config import PROJECT_ROOT
from backend.app.services.preprocessing import canonicalize_url, clean_html, financial_headline, normalize_title, parse_timestamp
from .import_historical_news import matched_tickers

REVISION = "12bc98283df6fd5edc9751e079ebdec2121b4cf7"
DATASET = f"https://github.com/Webhose/financial-news-dataset/tree/{REVISION}"
TERMS = "https://github.com/Webhose/free-news-datasets/blob/master/tou.MD"
REFERENCE_DATE = date(2026, 12, 6)
LOOKBACK = 30
ARCHIVES = {
    "negative_20261123065725": "24e6dc7e64cbad80902616e85dda8e03a94bfe4a82a4ea62e0def4c097b980b0",
    "negative_20261130065723": "f3feae2e1e40f82b1701351b1200261961e306880c07a3ba950aa7b8908ac0c9",
    "positive_20261116065715": "72462571b04b4838ffc427ce8afd633fc6d6c880576b8ce4e2ea8eddaeba682a",
    "positive_20261207065714": "a4c5dffe8034f9f32041daf2a1450c3cfa9d82e9d968dc4332bb689b7f721498",
}
EXCLUDED_SITES = {
    "nasdaq.com", "yahoo.com", "cnbc.com", "stocktwits.com", "newsbreak.com", "headtopics.com",
    "newswav.com", "wn.com", "aol.com", "slashdot.org",
}


def archive_path(directory, label, checksum):
    name = f"Financial and Economic News_{label}.zip"
    path = directory / name
    url = f"https://raw.githubusercontent.com/Webhose/financial-news-dataset/{REVISION}/Datasets/{quote(name)}"
    if not path.exists():
        data = bytearray()
        with httpx.stream("GET", url, follow_redirects=False, timeout=25) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                data.extend(chunk)
                if len(data) > 4_000_000:
                    raise ValueError(f"Archive exceeds the download limit: {name}")
        if sha256(data).hexdigest() != checksum:
            raise ValueError(f"Archive checksum mismatch: {name}")
        path.write_bytes(data)
    if sha256(path.read_bytes()).hexdigest() != checksum:
        raise ValueError(f"Archive checksum mismatch: {name}")
    return path, url


def prepare(archive_directory, output):
    archive_directory.mkdir(parents=True, exist_ok=True)
    companies = default_companies()
    start = REFERENCE_DATE - timedelta(days=LOOKBACK - 1)
    candidates = []
    archive_info = []
    source_dates = []
    rejected = Counter()
    for label, checksum in ARCHIVES.items():
        path, url = archive_path(archive_directory, label, checksum)
        with ZipFile(path) as archive:
            names = sorted(name for name in archive.namelist() if name.endswith(".json"))
            archive_info.append({"url": url, "bytes": path.stat().st_size, "sha256": checksum, "rows": len(names)})
            for name in names:
                row = json.loads(archive.read(name))
                timestamp = parse_timestamp(row.get("published"))
                if timestamp is not None:
                    source_dates.append(timestamp)
                raw_url = row.get("url") or ""
                canonical = canonicalize_url(raw_url)
                site = str((row.get("thread") or {}).get("site") or "").lower()
                host = urlsplit(canonical).hostname if canonical else None
                title = clean_html(row.get("title"))
                if not (timestamp and start <= timestamp.date() <= REFERENCE_DATE):
                    rejected["date_or_window"] += 1
                elif not (host and site and (host == site or host.endswith("." + site)) and row.get("uuid")):
                    rejected["missing_or_inconsistent_provenance"] += 1
                elif site in EXCLUDED_SITES or row.get("language") != "english":
                    rejected["publisher_or_language"] += 1
                elif len(tickers := matched_tickers(companies, title)) != 1 or not financial_headline(title):
                    rejected["relevance_or_eligibility"] += 1
                else:
                    candidates.append((timestamp, canonical, normalize_title(title), {
                        "external_id": row["uuid"], "ticker": tickers[0], "headline": row["title"],
                        "publisher": site, "published_at": row["published"], "source_url": raw_url,
                        "dataset_name": "Webz.io Financial News", "dataset_url": DATASET,
                    }))

    counts, duplicates = Counter(), Counter()
    keys = set()
    records = []
    for _, canonical, title, row in sorted(candidates, key=lambda entry: (*entry[:3], entry[3]["external_id"])):
        ticker = row["ticker"]
        identities = {(ticker, "url", canonical), (ticker, "title", title), (ticker, "id", row["external_id"])}
        if identities & keys:
            duplicates[ticker] += 1
        elif counts[ticker] < 50:
            keys.update(identities)
            records.append(row)
            counts[ticker] += 1
    if max(counts.values(), default=0) < 10:
        raise ValueError("The verified subset does not reach ten eligible records for any company.")
    output.mkdir(parents=True, exist_ok=True)
    subset = output / "financial_news.csv"
    with subset.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    manifest = {
        "dataset": DATASET, "revision": REVISION, "terms": TERMS,
        "use": "Local noncommercial research. Publisher rights remain separate. Keep source data private.",
        "archives": archive_info, "download_bytes": sum(item["bytes"] for item in archive_info),
        "source_date_range_utc": [min(source_dates).isoformat(), max(source_dates).isoformat()],
        "reference_date": REFERENCE_DATE.isoformat(), "lookback_days": LOOKBACK,
        "window_start": start.isoformat(), "original_timestamp_precision": "ISO 8601 timestamps with offsets",
        "selected_rows": len(records), "per_company": {company.ticker: counts[company.ticker] for company in companies},
        "duplicates_removed": {company.ticker: duplicates[company.ticker] for company in companies},
        "rejected": dict(rejected), "excluded_sites": sorted(EXCLUDED_SITES),
        "selection": "Exact single-company title relevance, financial headline screen, English, verified URL and original date. Deduplicate by URL, title and upstream ID. Earliest first, at most 50 per company.",
        "subset_sha256": sha256(subset.read_bytes()).hexdigest(),
    }
    (output / "dataset_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(manifest["per_company"])


if __name__ == "__main__":
    base = PROJECT_ROOT / "data"
    prepare(base / "phase7-3-verification", base / "historical")
