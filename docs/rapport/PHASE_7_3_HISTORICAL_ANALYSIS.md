# Phase 7.3 · Historical financial evidence and offline analysis

GDELT rate limits, context-only SEC filing metadata and the measured RSS coverage left a reproducibility gap. An importable historical snapshot provides a second analysis mode. The original live sources and their independent limitations still apply. After dataset acquisition and model provisioning, historical analysis makes no external financial collection requests.

## Dataset decision

| Candidate | Access and feasibility | Decision |
| --- | --- | --- |
| Webz.io Financial News | The distributor releases weekly research archives and permits academic sentiment analysis under its free-dataset terms. Downloaded four small pinned archives. They contain headlines, original URLs from the dataset, publisher domains, IDs and offset-bearing publication timestamps. Company associations were derived from the title. | Selected for local noncommercial analysis. |
| FNSPID | The original GitHub release carries CC BY-NC 4.0 at the dataset level. The Hugging Face tree is 29.6 GB including prices, and its original viewer has a conversion error. A filtered mirror returned dates, ticker, title and URLs through the viewer API, but the five latest sampled MSFT rows pointed to Nasdaq and had blank publisher fields. | Preferred the smaller explicit research distribution with populated publisher metadata. Publisher restrictions still apply independently of the dataset license. No full FNSPID or price files were downloaded. |

[Webz.io dataset at the pinned revision](https://github.com/Webhose/financial-news-dataset/tree/12bc98283df6fd5edc9751e079ebdec2121b4cf7) · [Webz.io usage terms](https://github.com/Webhose/free-news-datasets/blob/master/tou.MD) · [FNSPID paper](https://arxiv.org/abs/2402.06698) · [FNSPID license](https://github.com/Zdong104/FNSPID_Financial_News_Dataset/blob/main/LICENSE) · [FNSPID original files](https://huggingface.co/datasets/Zihan1004/FNSPID/tree/main) · [Filtered FNSPID mirror](https://huggingface.co/datasets/benstaf/FNSPID-filtered-nasdaq-100)

The four Webz.io archives at revision `12bc98283df6fd5edc9751e079ebdec2121b4cf7` totaled **9,870,559 bytes** and contained 3,465 source rows. Source publication values ran from November 1 to December 7, 2026 UTC. The common window was set to **November 7–December 6, 2026 UTC**, a 30-day window ending the day before the latest archive release. The choice used dataset coverage rather than model predictions. The compact output holds 50 headlines and their provenance, with no article bodies or vendor sentiment labels. Webz.io's license for access is limited and does not convey third-party publisher rights. The downloaded ZIPs, subset and demonstration database stay local. [Dataset manifest and hashes](../../data/historical/dataset_manifest.json)

The preparation script verifies each archive checksum, uses the recorded publication timestamp, checks the publisher domain against the recorded link, and applies the existing company and financial-headline filters. It requires an exact single-company match according to those filters. It excludes selected aggregators, a social source and channels reviewed in prior access checks. The recorded publisher domain identifies the archived source page. Syndicated stories can still appear at an intermediary. The procedure keeps one row per matching ticker and canonical URL, title or upstream ID. No exact duplicate survived to the point of selection in this snapshot. Reimporting the selected records did produce 50 recognized duplicates.

## Import and isolation

- The importer validates dates, supported tickers, meaningful headline text and original article URLs. It adds an explicit `historical_dataset` channel and one `historical_provenance` table in the same SQLite database. Original evidence tables and stored report JSON remain usable. Imports are transactional and repeated imports preserve the first accepted evidence and provenance. A missing original URL is an import rejection in this implementation.
- Original timestamp offsets normalize to UTC. A date-only CSV value retains its publication date and a null timestamp. Historical queries use the stored UTC publication date or the source date-only value. A past reference date includes the full UTC day and the preceding `lookback_days − 1` days. The same period controls inspection, scoring, aggregation and citations. Import and execution dates are stored separately.
- Live queries exclude imported evidence. Historical mode forces cached-only and rejects refresh. The graph still reuses document-level scores, scores missing predictions and assesses the same indicative threshold of ten. The report cache is scoped to the saved run. The historical prompt also includes its reference date, window and dataset, instructs the model to avoid later events, and continues to use the existing citation, language and numerical restrictions with one optional repair.
- The dashboard provides shared Live and Historical controls, supports date and window selection and shows the imported source in Market News. Overview, agent traces and report views identify the period and mode. The Architecture page shows both ingestion paths into the same processing pipeline.

## Measured demonstration

| Company | Available | Eligible | Scored | Known dates | Publishers | Evidence status |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| MSFT | 2 | 2 | 2 | 2 | 2 | Insufficient |
| NVDA | 31 | 31 | 31 | 31 | 28 | Completed |
| AAPL | 9 | 9 | 9 | 9 | 9 | Insufficient |
| TSLA | 5 | 5 | 5 | 5 | 5 | Insufficient |
| AMZN | 3 | 3 | 3 | 3 | 3 | Insufficient |

The first import inserted 50 documents in 0.145 s. The second inserted zero in 0.062 s. NVDA reached the threshold and recorded four positive, thirteen negative and fourteen neutral predictions, giving mean sentiment −0.346696 for the imported sample. Its first run took 84.40 s end to end, including the 42.20 s FinBERT scoring stage with initial model load and the 42.04 s synthesis stage. A second cached-only NVDA run reused all 31 predictions in 0.044 s. An empty 30-day NVDA control through December 6, 2025 returned insufficient data with no collection. Automated coverage also verified that an empty run with synthesis enabled produces a skipped report. No historical execution attempted external news collection. [Recorded runs and trace](../../data/phase7-3-verification/demonstration.json)

The single real report request used the existing local `qwen3:4b-instruct` configuration. Its first draft triggered the numerical guard. One repair passed structural validation and attached three valid citation IDs mapped to stored source URLs. The report ID is `d0d609da-09b3-4e47-b74c-cdd38641cbf6`. The accepted synthesis summarizes the subset exposed by the prompt, while the verified FinBERT aggregates cover all 31 scored items. Structural acceptance gives no assurance that every interpretation is supported. This one request is separate from the Phase 7 result of one accepted report in five experiments.

The isolated SQLite backup passed integrity and foreign-key checks. It retained all 23 original articles, 24 observations, five predictions, 11 workflow runs and 31 reports. All 67 backend tests, dependency checks, frontend type checking, lint, three frontend tests and the production build passed. A focused Edge check on a second copy exercised both modes, date selection, 31 cached predictions, evidence and report citations, the architecture tour, and Light and Dark themes. It recorded zero external browser requests and zero unhandled page errors.

## Limitations

Coverage is incomplete and biased by archive and publisher selection, including the archive provider's positive and negative search filters. Related headlines can repeat one event, and single-company matching cannot fully resolve the target of sentiment. Publications and source URLs are carried from the dataset. Unavailable links limit independent verification, and dates were not independently checked on publisher pages. Ten items is a coverage heuristic. Historical headlines cannot describe current conditions or establish future price performance. The models may have seen later events in pretraining, so the analysis is not a strictly point-in-time backtest. This phase measured feasibility and evidence availability. The Phase 7 classification and factual-grounding measurements remain separate.

## Reproduction and defense walkthrough

From the project root, use the local Python environment. The preparation command acquires only the pinned ZIPs if they are missing, then builds the same CSV and manifest. The verification command creates the isolated database from the existing Phase 7 backup, imports twice, and runs the demonstration. The optional flag uses the installed Ollama model for one report request and its bounded repair. To repeat on the same machine, archive the earlier verification database and measurements first.

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_historical_news
.\.venv\Scripts\python.exe -m scripts.import_historical_news --file data/historical/financial_news.csv --dry-run
$env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe -m scripts.verify_historical_analysis --synthesize
```

For an import-only workflow, back up the Phase 7 database separately before importing. Use a fresh destination for this alternative to the verification command.

```powershell
.\.venv\Scripts\python.exe -m backend.verify_finbert copy-database data/phase7-evaluation/evaluation.sqlite3 data/phase7-3-verification/historical.sqlite3
.\.venv\Scripts\python.exe -m scripts.import_historical_news --file data/historical/financial_news.csv --database data/phase7-3-verification/historical.sqlite3
```

**Terminal 1** (FastAPI). Start local Ollama separately if generating new reports.

```powershell
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path 'data/phase7-3-verification/historical.sqlite3').Path
$env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2** (Next.js).

```powershell
Set-Location frontend
$env:NEXT_TELEMETRY_DISABLED = '1'
$env:NEXT_PUBLIC_API_URL = 'http://127.0.0.1:8000'
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

**Terminal 3** (read metrics or run the agent).

```powershell
$scope = 'analysis_mode=historical&as_of_date=2026-12-06&lookback_days=30'
Invoke-RestMethod "http://127.0.0.1:8000/api/sentiment/NVDA?$scope"
Invoke-RestMethod -Method Post "http://127.0.0.1:8000/api/agent/run/NVDA?$scope&collection_mode=cached_only&max_documents=50"
```

For the defense, open the dashboard with `?ticker=NVDA`, choose **Historical**, set **December 6, 2026** and **30 days**, and run with a maximum of **50** documents. The section displays the 31 headline sample and the actual trace. Open the saved report and distinguish its validation status from the backend-verified sentiment counts and the evidence limitations.
