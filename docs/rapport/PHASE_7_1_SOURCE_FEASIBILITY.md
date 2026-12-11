# Phase 7.1 · Twitter/X source feasibility

**Decision on December 11, 2026: live collection unavailable under the project's access and budget constraints.** The goal was to supplement rate-limited GDELT headlines and context-only SEC filings with relevant, dated financial publisher posts. X's terms effective October 9, 2026 require prior written consent for scraping. The project's permitted-access condition was not met. The official X API charges for usage, so it did not provide a verified zero-cost alternative for this use. The browser feasibility gate stopped before installation, browser startup or any requests to publisher profiles. [X Terms of Service](https://x.com/en/tos) · [X automation rules](https://help.x.com/en/rules-and-policies/x-automation) · [Official API pricing](https://docs.x.com/x-api/getting-started/pricing)

## Upstream inspection and offline verification

The audited MIT-licensed repository snapshot was `62580cfb0359db4f6000e35afc796140a9445950` (August 17, 2026). Its setup metadata uses version **6.2.2**, also the latest published PyPI version reviewed (September 7, 2024). No scraper package or browser driver was installed. Python 3.11.9 ran the offline fixtures successfully. The package declares Python ≥3.8 and pins Selenium 4.7.0, Selenium Wire 5.1.0, webdriver-manager 4.0.2 and other dependencies. A successful offline fixture does not verify installation or compatibility of that dependency set with a current driver. The source supports Chrome via ChromeDriver and Firefox via GeckoDriver and invokes webdriver-manager for driver provisioning. The machine had Chrome 158.0.8127.108. No driver version or live browser cleanup was measured. [Pinned source](https://github.com/shaikhsajid1111/twitter-scraper-selenium/tree/62580cfb0359db4f6000e35afc796140a9445950) · [PyPI release](https://pypi.org/project/twitter-scraper-selenium/6.2.2/)

| Check | Finding |
| --- | --- |
| Return value | `scrape_profile(..., output_format="json")` without a filename serializes a dictionary keyed by post ID to a Python string. Offline tests confirmed object JSON, `"{}"` for an empty dictionary and `"null"` when the scrape method returns `None`. The filename branch writes a file. |
| Timestamp | The source reads the first post `time` element's `datetime` attribute and uses dateutil to emit ISO 8601. It can return `None`. A synthetic `2021-08-26T17:02:38Z` fixture became `2021-08-26T17:02:38+00:00`. Missing and invalid values returned `None`. This date is fixture input and the current website's markup remains unverified. |
| Pinned, reposted and quoted content | There is no pinned-post flag or explicit ordering guarantee. Repost status is inferred from an author mismatch. Quoted content has no dedicated boundary, and the text extractor takes the first matching language element. There is no reliable truncation flag or expansion of long posts in this path. |
| Limits and failures | The requested count caps the returned dictionary. Scrolling can continue while new DOM elements appear. The readiness loop has no overall deadline, and the per-wait limit and empty-batch budget do not guarantee a bounded browser run. Some failures are logged and can surface as empty, null or partial output. |
| Cleanup | The inspected commit's two upstream fake-driver tests passed. They verify startup failure handling and one close and quit for an active driver. No browser process was created in this verification. |

Reuters Business (`ReutersBiz`), Bloomberg (`business`), CNBC, FT, WSJ and Yahoo Finance were candidate publishers. Publisher account ownership and authorized timeline access were not validated. No profile was tested or enabled. Live collection duration, live timestamp validity, URL counts and coverage improvement are unavailable. The offline timestamp and return-value checks took about 0.0055 s in the recorded verification. The optional third-party API and proxy paths were outside the evaluation.

## Existing-source baseline

The production API ran in-process against a SQLite backup of the Phase 7 database at `data/phase7-1-verification/sources.sqlite3`. A 14-day cached-only Microsoft request completed in about 0.124 s. The harness blocked collection and Ollama HTTP and verified no FinBERT inference. This is a fresh verification of the existing cached path, independent of the Phase 7 measurements.

| Measure | Existing sources, cached 14-day MSFT window | Existing sources plus X |
| --- | ---: | --- |
| Unique available documents | 1 | Unavailable |
| Unique eligible documents | 0 | Unavailable |
| Scored documents | 0 | Unavailable |
| Represented publishers / source types | 1 / 1 | Unavailable |
| Documents with known publication dates | 0/1 | Unavailable |
| Scored publication-date coverage | Undefined, zero scored | Unavailable |
| Mean sentiment | Unavailable | Unavailable |
| Collection rounds / source failures | 0 / 0 in cached-only mode | Unavailable |
| Evidence status | `insufficient_data`, below the ten-document threshold | Unavailable |

The single in-window item was a GDELT context-only record with an unknown publication date. The cached workflow used its existing observation-time fallback to determine the window. Two stored Microsoft SEC EDGAR records remained context-only with no predictions. The historical Microsoft run and validated English report were retrievable. The original Phase 7 run separately had 13 available and five scored records. This check did not contact GDELT or SEC. The regression suite covered GDELT success and HTTP 429 and SEC context handling with controlled responses. SQLite integrity returned `ok` with zero foreign-key violations on the Phase 6, Phase 7 and verification databases. The copy retained all 23 articles, 24 observations, five predictions, 11 historical runs and 31 reports from Phase 7 and appended one verification run. [Local verification record](../../data/phase7-1-verification/feasibility.json)

## Implications for a future permitted source

With authorized publisher access, accept only an original timezone-aware publication timestamp. Normalize it to UTC, apply the requested lookback against one reference time, reject missing, invalid, future and out-of-window dates, and keep collection time separate. Bounded timelines give partial coverage. Pinned and out-of-order posts rule out stopping at the first old item. Confirm publisher ownership and match company names, aliases or ticker boundaries in the text. Exclude ordinary reposts and unresolved multi-company sentiment. Deduplicate by post ID and canonical status URL, plus identical text or linked articles where supported. Preserve corroborating source observations while counting each document once. Distinct coverage of one event can still be correlated.

An authorized source would join the existing bounded LangGraph collection and emit its own failures. Cached-only would use stored evidence, while automatic mode could fetch and reuse a bounded publisher window across tickers. Browser-based access would require enforceable driver deadlines, isolated execution and cleanup. Synthesis would keep original evidence URLs and treat publisher text as untrusted input. The Phase 7 FinBERT metrics concern SEntFiN headlines. Short posts, cashtags, truncation and publisher selection can change the classification task. Ten analyzed items remain an indicative coverage threshold, and publisher output cannot establish representative public sentiment.

One zero-cost alternative for a separate feasibility review is the U.S. DOJ Antitrust Division press-release RSS feed. DOJ provides it for automatic notifications and generally permits reuse of its own public-domain material. It could supply dated regulatory context but has narrow, event-driven coverage. It was not collected or enabled in Phase 7.1. [Official RSS list](https://www.justice.gov/atr/news-feeds) · [DOJ reuse policy](https://www.justice.gov/legalpolicies)

## Reproduce the offline checks

Run from the repository root in PowerShell. A fresh audit checkout needs GitHub access for the first four lines. Existing Python dependencies are sufficient. The final command backs up Phase 7 into the dedicated Phase 7.1 path and replaces any earlier Phase 7.1 verification copy.

```powershell
$upstream = 'data/phase7-1-verification/upstream'
git init $upstream
git -C $upstream fetch --depth 1 https://github.com/shaikhsajid1111/twitter-scraper-selenium.git 62580cfb0359db4f6000e35afc796140a9445950
git -C $upstream checkout --detach FETCH_HEAD
.\.venv\Scripts\python.exe -m unittest discover -s "$upstream/tests" -p test_profile_driver_cleanup.py -v
.\.venv\Scripts\python.exe -m evaluation.verify_twitter_feasibility
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe -m pip check
```

There is no Twitter collector, setting, API filter or screenshot to reproduce. To inspect the existing cached workflow over HTTP, use `sources.sqlite3` with the current backend. This request adds a run to the verification copy.

```powershell
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path 'data/phase7-1-verification/sources.sqlite3').Path
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
# In a second terminal
Invoke-RestMethod -Method Post 'http://127.0.0.1:8000/api/agent/run/MSFT?collection_mode=cached_only&lookback_days=14'
```
