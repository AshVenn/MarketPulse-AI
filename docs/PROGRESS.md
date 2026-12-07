# MarketPulse AI progress

## 2026-12-03 · Phase 1

Delivered the FastAPI application, typed health route, development CORS, environment configuration, and SQLite initialization through SQLAlchemy Core. Added automated checks, setup instructions, project guidance, and architecture documentation. The database schema is empty pending the ingestion phase.

### Environment and decisions

- The existing `.venv` referenced a missing base interpreter. Installed Python 3.11.9 under the ignored `.python-runtime/` directory using `uv` and updated `.venv/pyvenv.cfg` to use it. Kept the existing package set and Windows security settings.
- Imported all 38 installed distributions through their Python modules. Pandas 3.1.2 and NumPy 2.4.6 each processed a test input. SQLAlchemy 2.1.9 reported its compiled extensions available and returned `1` from a SQLite query.
- Used SQLAlchemy Core with SQLite 3.46.0, WAL, per-connection foreign key enforcement, and short-lived connections. FastAPI initializes storage during startup and disposes of the engine during shutdown.
- Pydantic Settings loads the root `.env` when present. Process environment variables take precedence. Local CORS origins are configurable, and the default allowlist covers the two loopback frontend origins on port 3000.
- Added the mandatory $0 runtime constraint to the project documentation. Specified local FinBERT, Ollama with configurable `qwen3:4b-instruct`, local LangGraph and SQLite, telemetry opt-outs, source terms, and graceful handling of outages. Ollama setup and model downloads belong to their later implementation phases.

### Executed verification

| Check | Observed result |
| --- | --- |
| `git status --short` | The workspace has no Git metadata. Git status is unavailable. |
| `.venv/Scripts/python.exe --version` | Python 3.11.9 |
| `.venv/Scripts/python.exe -m pip list` and import subprocesses | 38 distributions imported successfully |
| `.venv/Scripts/python.exe -m pip check` | No broken requirements |
| `.venv/Scripts/python.exe -m pip install --no-index --dry-run -r backend/requirements.txt` | All Phase 1 requirements satisfied in the repaired environment |
| `.venv/Scripts/python.exe -m pytest backend/tests -q` | 5 passed in 1.55 s. Starlette emitted one deprecation warning for HTTPX-backed `TestClient`. |
| `.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` | Startup completed on loopback |
| PowerShell `Invoke-WebRequest` to `/health` | HTTP 200 with `{"status":"ok"}` and the expected CORS header for `http://localhost:3000` |
| PowerShell `Invoke-WebRequest` to `/docs` and `/openapi.json` | Both returned HTTP 200. The docs contained Swagger UI markup, and the schema declared `GET /health`. |
| Read-only Python `sqlite3` query against `data/marketpulse.sqlite3` | File present, journal mode `wal`, `PRAGMA integrity_check` returned `ok`, and `SELECT 1` returned `1` |

The tests cover startup file creation, the health and documentation endpoints, CORS, `.env` loading and process overrides, WAL, foreign keys, persistence after reopening, rollback, and connection closure.

After the zero-cost documentation update, reran `.venv/Scripts/python.exe -m pytest backend/tests -q`. All 5 tests passed in 1.30 s with the same Starlette deprecation warning.

### Remaining items

- The missing `.git` directory prevents repository status and history checks. This phase created no commits and wrote no credentials. The `.env.example` file contains local defaults, and `.gitignore` excludes private environment files and SQLite artifacts.
- The Starlette test-client deprecation warning remains. Phase 1 verification used the repaired environment and satisfied requirements from its existing package set.

## 2026-12-03 · Phase 2

Implemented the five-company registry, typed UTC document schema, async source adapters, article normalization and relevance checks, provenance-aware deduplication, SQLite persistence, and the three news endpoints. Phase 2 uses the existing zero-cost local backend and SQLite database.

### Source verification and decisions

- The Google News search endpoint returned HTTP 200 with an RSS 2.0 payload during the diagnostic. The feed's own notice restricts it to personal feed readers, and the host's robots file disallows the RSS path for automated access. The adapter reports `disabled` in collection runs. [Google terms](https://policies.google.com/terms) · [Robots rules](https://news.google.com/robots.txt)
- The Yahoo Finance feed host's robots file returned HTTP 200 with `Disallow: /`. The feed endpoint was left unqueried after that check. The adapter reports `disabled`. The RSS parsers for both disabled sources were verified with synthetic fixtures. [Yahoo terms](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html?.intl=us&.lang=en-US) · [Robots rules](https://feeds.finance.yahoo.com/robots.txt)
- GDELT returned JSON article lists and also returned HTTP 429 during earlier NVIDIA runs. It advertised a minimum interval of five seconds. Earlier API runs still returned stored EDGAR disclosures when GDELT failed, demonstrating partial success with real requests. [GDELT DOC API](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)
- Added the public SEC EDGAR Submissions API as the second enabled channel. It returned HTTP 200 with filing metadata for both companies. EDGAR supplies issuer disclosures with source links and acceptance timestamps. GDELT supplies indexed news from publishers. [SEC EDGAR API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)

### Live API verification

Final localhost Uvicorn run on December 3, 2026, using real upstream requests and a separate SQLite database. `/health`, `/docs`, `/openapi.json`, `/api/companies`, both collection requests, and the filtered stored-news requests returned HTTP 200. The first count in each source column is candidates examined before filtering. The second count is stored article observations from that source.

| Ticker | Request | Google News | Yahoo Finance | GDELT candidates / stored | EDGAR candidates / stored | Irrelevant | Outside lookback | Duplicates | Unique stored |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | 14 days, limit 10 per source | 0, disabled | 0, disabled | 10 / 6 | 10 / 1 | 4 | 9 | 0 | 7 |
| AAPL | 45 days, limit 15 per source | 0, disabled | 0, disabled | 15 / 0 | 15 / 3 | 15 | 12 | 0 | 3 |

Collection durations were 19.098 seconds for NVDA and 30.592 seconds for AAPL. Neither final run discarded malformed entries. All 15 GDELT candidates for Apple failed the title relevance check. The final database contained ten article rows and ten observations. Integrity returned `ok`, the foreign-key check returned zero violations, and replaying all ten real records created zero new rows or observations. The [offline snapshot](demo/phase2-news-snapshot.json) holds three metadata records selected from these responses. It is not loaded into the application database.

For example, `GET /api/news/NVDA?source=sec_edgar&limit=1` returned `total: 1` with `NVIDIA (NVDA) — SEC Form 8-K (0001045810-26-000090)` as its first document. The record's `published_at` was `2026-11-23T13:57:54Z` and `collected_at` was `2026-12-03T15:22:45.214336Z`. [Official filing index](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/0001045810-26-000090-index.htm)

### Automated verification and limitations

- `.venv/Scripts/python.exe -m pytest backend/tests -q` returned 33 passing tests in 2.54 seconds, including all five Phase 1 tests. It emitted the existing Starlette HTTPX test-client deprecation warning. Collector tests use mocked HTTP and cover parsing, timeouts, rate-limit cooldowns, partial failures, and empty or malformed responses. Repository tests cover URL and title deduplication, provenance, reopening, and concurrent idempotent writes.
- `.venv/Scripts/python.exe -m pip check` reported no broken requirements. The requirements dry run confirmed the pinned Feedparser package was installed.
- GDELT can rate-limit requests and can return articles that mention a company only in the body. The title-based filter favors precision, so retained news coverage varies by ticker. The second enabled channel offers filings, which have different coverage from independently written news. Model inference and the frontend belong to later phases.

## 2026-12-03 · Phase 2.1 data quality

### Search and sentiment eligibility

- Phase 2 saved accepted records and rejection counts. The exact 15 rejected Apple headlines were not retained, and replaying that query returned HTTP 429. In a separate historical Apple run with broader terms, the saved iPhone settings guide is now rejected. A headline explicitly about Apple's difficulty repairing iPhone screens remains useful context but does not qualify for sentiment. GDELT searches full article text, while the local filter checks the returned headline or description. A mention in the body alone can produce an upstream hit without a local match. [GDELT DOC API](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)
- Switched GDELT to its documented `hybridrel` ranking and made Apple's search terms more specific to earnings, shares, revenue, and shipments. The relevance filter recognizes ticker-led headlines with financial or business context. It continues to reject ambiguous names and consumer-only product tips. The adapter uses one query per ticker per attempt and keeps its configured result cap, pacing, and bounded retries. [GDELT ranking and result limits](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/)
- The API now exposes `sentiment_eligible` and nullable `sentiment_text`. The latter is the only input future scoring should accept. Use it only when non-null and never substitute the original title for a null value. Screening currently requires a headline with at least five words and a market or business signal, and excludes stock quote labels. Headline screening is heuristic and does not establish sentiment or validate reported facts. The fields are computed for existing and new records without a SQLite migration. A duplicate merge prefers an eligible representative while retaining its source observations.
- Investigated two official SEC filings. Apple's 10-K contains substantive prose in Management's Discussion and Analysis alongside tables, but its primary HTML is about 1.65 MB. NVIDIA's compact 8-K exhibit describes an officer transition. Filing labels and the structured submissions feed do not supply an interchangeable excerpt, and useful sections vary by form. The time-boxed implementation retains official filing links as context. All EDGAR records have `sentiment_eligible=false` and `sentiment_text=null`. No new filing downloads were added to the collector. [Apple 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm) · [NVIDIA 8-K exhibit](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nov23pressrelease.htm) · [SEC fair access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)

### Live verification

Ran the collection API with real upstream HTTP requests against an isolated copy of the 10-record Phase 2 database. All four requests returned HTTP 200. The table counts candidates before filtering, and `New` is the number of records added to that copy.

| Ticker and request | GDELT | EDGAR candidates | Irrelevant | Outside lookback | Duplicates | New | Eligible returned |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL, 45 days, cap 25 | 0, HTTP 429 | 25 | 0 | 22 | 0 | 0 | 0 |
| NVDA, 14 days, cap 20 | 0, timed out | 20 | 0 | 19 | 0 | 0 | 0 |
| MSFT, 30 days, cap 20 | 20 | 20 | 8 | 18 | 1 | 13 | 5 |
| AAPL, 14 days, cap 10, no retry | 0, HTTP 429 | 10 | 0 | 10 | 0 | 0 | 0 |

MSFT added 11 distinct GDELT headlines and two EDGAR links. Five of those headlines qualified for sentiment. The copy grew from **10 to 23 unique records** with 24 source observations. All five eligible records were MSFT headlines. Replaying all 23 stored records created zero new rows. SQLite integrity returned `ok`, and `PRAGMA foreign_key_check` returned no violations. Apple remains blocked for live GDELT coverage in this run, so the updated search quality could not be measured on fresh Apple results.

### Automated verification

`.venv/Scripts/python.exe -m pytest backend/tests -q` returned **36 passing tests** in 2.59 seconds with the existing Starlette deprecation warning. Coverage includes GDELT ranking, Apple ticker context and consumer-tip rejection, sentiment fields in the collection and read APIs, SEC and quote-label exclusion, and preservation of eligible text through duplicate merging.

## 2026-12-03 · Phase 3 local FinBERT

- Added a lazily loaded CPU classifier, a SQLite prediction repository, aggregation, and `POST /api/analyze/{ticker}`, `GET /api/sentiment/{ticker}`, and `GET /api/sentiment/{ticker}/documents`. Scoring passes the exact nonempty eligible `sentiment_text`. SEC EDGAR remains context-only. Reads exclude predictions whose text hash, revision or token limit is stale. Forced reanalysis updates the existing row for the same prediction identity.
- Verified Python 3.11.9, PyTorch `2.15.0+cpu`, Transformers `5.25.1`, safetensors `0.8.0`, and `huggingface-hub` `2.5.0`. The Intel Core i5-11400H machine exposed 15.84 GiB usable RAM and a 4,096 MiB RTX 3050 Ti. PyTorch reported no CUDA runtime. The pinned cached snapshot loaded offline on CPU, without dependency reinstall or model download. Revision `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031` had 109,484,547 model parameters. [Model and weight license](https://huggingface.co/ProsusAI/finbert)
- The three synthetic examples produced positive, negative, and neutral labels with scores `+0.906384`, `−0.966937`, and `−0.044890`. Full probabilities are in the [French experiment report](rapport/RESULTATS_EXPERIMENTAUX.md). This smoke test precedes formal evaluation.
- Created `data/phase3-verification/finbert.sqlite3` from `data/phase2-1-verification/20261203T153916179564Z/live.sqlite3` using SQLite backup. All 23 articles and 24 observations were preserved. Real Uvicorn requests returned HTTP 200 for the existing routes and all three new routes. The five eligible MSFT headlines yielded zero positive, three negative, and two neutral predictions. Mean sentiment was `−0.531804`, mean confidence `0.926455`, and coverage 100% of eligible headlines. No other company had eligible records in this snapshot. All five scored titles lack a known publication timestamp. The API showed the warning for a sample below ten.
- A repeated MSFT request reused five scores. A forced rerun processed five updates. SQLite still contained five predictions with distinct text hashes, integrity returned `ok`, and the foreign-key check returned no violations. The Phase 2.1 database was used read-only; all prediction writes went to its copy.
- An offline benchmark measured 8.277 s for first load, median warm latency of 35.3 ms per short text, throughput of 74.79 texts/s over five batches of eight, and peak process working set of 774.0 MiB.
- `python -m pytest backend/tests -q` in `.venv` returned **41 passed in 8.38 s**, including the previous 36 tests. `pip check` found no dependency conflicts. Automated tests simulated model inference, while the model, API, benchmark, and synthetic examples were verified separately against real local weights.
- The [capture index](rapport/INDEX_CAPTURES.md) lists the three essential screenshots and exact commands. Verified the compact Microsoft PowerShell output against Uvicorn on port 8000. The existing `05` and `06` PNG files were preserved. The aggregation view `07` remains to be captured.

## 2026-12-03 · Phase 4 local LangGraph orchestration

- Verified the existing LangGraph `1.2.25` installation, a clean `pip check`, and **41 passing baseline tests**. Added a typed `StateGraph`, local timed node traces, structured evidence, and SQLite workflow history. The request defaults to cached-only. Automatic runs reuse current predictions, score missing text when needed, and can make one initial collection round and one GDELT recency follow-up. An HTTP 429 stops the source attempt, preserves its cooldown, and precludes a follow-up to that source.
- Compiled the seven workflow nodes and exported their conditional transitions directly to [the Mermaid diagram](agent-workflow.md). The two new report captures are listed in the [French capture index](rapport/INDEX_CAPTURES.md). Verified the compact PowerShell formatting using the recorded Microsoft response. Preserved all seven previous PNG files, including the Phase 3 aggregation capture now present.
- Live Uvicorn requests executed `cached_only` with a 45-day lookback and a 25-document cap against `data/phase4-verification/agent.sqlite3`, a copy of `data/phase3-verification/finbert.sqlite3`. All three new endpoints returned HTTP 200. MSFT and TSLA traversed `inspect_data → aggregate → assess_evidence → prepare_evidence`. Neither run made external collection requests or started FinBERT inference.
- MSFT run `2386bfba-dab9-4b14-8fda-e876f1aa71ad` reused five current predictions in a 13-document sample, with three negative and two neutral labels, mean `−0.531804`, 100% eligible coverage, and two publishers for the scored titles. It returned `insufficient_data` below the threshold of ten and retained five scored citations and three context citations. The five scored records had unknown publication dates. TSLA run `56869816-7f0d-44d9-b3e0-bcd79e05fc21` returned `insufficient_data`, null sentiment and zero citations.
- Both runs persisted and were retrieved verbatim, and ticker-filtered history pagination worked. SQLite retained 23 articles, 24 source observations, and all five original predictions with unchanged revision, text hash and analysis timestamps. Integrity returned `ok` and the foreign-key check returned no violations.
- Final suite **49 passed in 11.05 s**, including the 41 baseline tests. Controlled routing tests used mocked HTTP and inference for automatic collection, source cooldowns and failures, refresh, stale predictions, local model unavailability, and the two-round budget. Live verification covered cached-only paths. The real sample remains small, and publication-date coverage remains incomplete. [French experimental results](rapport/RESULTATS_EXPERIMENTAUX.md)

## 2026-12-07 · Phase 5 refactoring and local synthesis

- Baseline on `main` at `5c9cd5d` used Python 3.11.9 and a clean `pip check`. **49 tests passed in 39.02 s**. The only initial working-tree addition was the student's Phase 5 screenshot directory. Its existing PNG was preserved.
- Simplified backend function signatures, removed the collector `Protocol`, and made batching, collection selection and routing more explicit. Files kept their existing responsibilities. FastAPI/Pydantic declarations, dataclass fields and LangGraph state/runtime annotations remain where the frameworks use them. Added French comments that explain model scoring, reuse, eligibility and citation decisions.
- Before adding synthesis, the refactored backend passed **49 tests in 12.08 s**, `pip check` remained clean, and the OpenAPI document matched the baseline exactly. Real Uvicorn requests verified health, Swagger, companies, stored news, sentiment and history. A cached-only MSFT regression run reused five scores on `data/phase5-verification/synthesis.sqlite3`, copied from the Phase 4 database using SQLite backup.
- Verified the installed Ollama `0.40.21` and the local Qwen3 Instruct manifest, `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`. The server listed GGUF `Q4_K_M`, 4.0B parameters and 2,497,293,803 stored bytes. Added async chat calls, structured output validation with at most one repair, optional LangGraph synthesis, and SQLite report history. [Ollama model and license](https://ollama.com/library/qwen3:4b-instruct)
- Live Uvicorn and Ollama requests generated French report `b08dab40-76ce-40a8-ae32-3aad7e4590e8` from the historical Microsoft evidence and returned it verbatim through both retrieval and cache reuse. The original period, three negative and two neutral labels, mean sentiment `−0.531804`, five unknown publication dates, and two original citation URLs were checked. The report retains `insufficient_data`. A forced regeneration produced a second validated report. Tesla report `136a8f14-006a-443b-990e-730ab5cd25c5` carried no synthesis, citations, sample mean or inference attempts.
- With the model resident, the accepted runs generated 232 and 295 tokens at 21.96 and 20.20 tokens/s. An earlier rejected cold draft took 4.422 s to load the model and generated at 22.28 tokens/s. An earlier English draft, conflicting numerical prose, unsupported links and truncation informed the final prompt and validation. Citation, language and numerical guards are limited checks and the experiment includes a human comparison with the original headlines. [Measured results and actual French synthesis](rapport/RESULTATS_EXPERIMENTAUX.md)
- Compared both SQLite databases row by row. All 23 articles, 24 observations, five predictions and four original workflow runs were preserved. Both integrity checks returned `ok` and both foreign-key checks were clean. The final automated suite passed **64 tests**. `pip check` passed, and the real offline FinBERT CPU smoke test reproduced its three expected scores. The updated graph was exported from the compiled workflow.
- The [comprehension guide](GUIDE_COMPREHENSION.md) and [code reading order](ORDRE_LECTURE_CODE.md) describe the current backend in French. Capture 10 was preserved. The [capture index](rapport/INDEX_CAPTURES.md) pins the verified Microsoft report for capture 11.
