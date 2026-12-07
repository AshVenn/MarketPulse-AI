# MarketPulse AI

*Agent de veille et de synthèse de sentiment de marché multi-sources.*

MarketPulse AI is a project to turn financial news into company-level sentiment signals and evidence-based reports. The backend now collects, filters, deduplicates, and stores company coverage for NVDA, AAPL, MSFT, TSLA, and AMZN.

## Zero-cost academic project

The non-commercial MVP has a $0 budget. The API, LangGraph workflow, SQLite storage, and model inference run locally without subscriptions, commercial LLM API keys, cloud services, or trial credits. The workflow keeps its trace in SQLite. New article collection uses free public RSS feeds and APIs and requires internet access.

`ProsusAI/finbert` runs locally on CPU for English financial sentiment. Ollama serves `qwen3:4b-instruct` locally for evidence-based report synthesis. [Model licenses, hardware, and source terms](docs/ARCHITECTURE.md#models-and-hardware)

## Run locally on Windows

From the project root, use a Python 3.11 virtual environment at `.venv`. If one needs to be created and Python 3.11 is available via the Windows launcher, run `py -3.11 -m venv .venv`.

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }  # Optional
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Use a second PowerShell session to call the API.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

The health endpoint returns `{"status":"ok"}` after application startup. Swagger UI is served at `http://127.0.0.1:8000/docs`, and the OpenAPI schema is at `http://127.0.0.1:8000/openapi.json`.

| Environment variable | Default |
| --- | --- |
| `MARKETPULSE_DATABASE_PATH` | `data/marketpulse.sqlite3` relative to the repository root |
| `MARKETPULSE_CORS_ORIGINS` | JSON array containing `http://localhost:3000` and `http://127.0.0.1:3000` |
| `MARKETPULSE_COLLECTION_TIMEOUT_SECONDS` | `15` per request |
| `MARKETPULSE_COLLECTION_RETRIES` | `1` retry for transient failures |
| `MARKETPULSE_COLLECTION_LOOKBACK_DAYS` | `7`, configurable from 1 to 90 |
| `MARKETPULSE_COLLECTION_LIMIT_PER_SOURCE` | `25`, configurable from 1 to 50 |
| `MARKETPULSE_COLLECTION_USER_AGENT` | `MarketPulseAI/0.1 (academic news research)`. Set a project identifier and contact for SEC traffic in a shared deployment. |
| `MARKETPULSE_COMPANIES` | Optional JSON array replacing the registry. Each entry requires `ticker`, `name`, and `search_terms`. It can also specify `aliases`, `product_aliases`, `context_terms`, `excluded_phrases`, and a ten-digit `sec_cik`. |

Process environment variables override values from the root `.env` file. Keep local configuration and credentials in `.env` or the process environment.

## Collect and browse company news

```powershell
$base = 'http://127.0.0.1:8000'
Invoke-RestMethod "$base/api/companies"
$run = Invoke-RestMethod -Method Post "$base/api/collect/NVDA?lookback_days=14&limit=10"
$run.sources
$run.stats
Invoke-RestMethod "$base/api/news/NVDA?source=gdelt&limit=10&offset=0"
```

`POST /api/collect/{ticker}` accepts `lookback_days` and a `limit` for candidates from each source. `GET /api/news/{ticker}` paginates stored documents and can filter by any channel recorded in their provenance. Unknown tickers return HTTP 404. If every enabled source fails, collection returns HTTP 503 with per-source details. Genuine empty and partial results return HTTP 200. `new_count` counts records newly stored. `duplicates_removed` counts candidates merged within the current run.

The two enabled channels are GDELT, which indexes independent news, and SEC EDGAR, which provides issuer filings. Google News and Yahoo Finance report `disabled` because their current access rules do not permit this collector. Collectors preserve missing descriptions and publication dates as `null`. GDELT's index timestamp is exposed separately as `source_seen_at`. [Source endpoints and terms](docs/ARCHITECTURE.md#public-sources-and-failure-handling)

## Offline demonstration

The [snapshot](docs/demo/phase2-news-snapshot.json) contains one collected GDELT headline and two EDGAR filing labels, with original links, source attribution, and UTC collection times. It is a historical excerpt for demonstration. The live API reads SQLite, and the automated tests use separate synthetic fixtures.

```powershell
$snapshot = Get-Content -Raw -Encoding UTF8 docs/demo/phase2-news-snapshot.json | ConvertFrom-Json
$snapshot.documents | Format-Table ticker, source, title, collected_at
```

## Analyze stored news with local FinBERT

The verified CPU environment uses Python 3.11.9, PyTorch `2.15.0+cpu`, Transformers `5.25.1`, safetensors `0.8.0`, and `huggingface-hub` `2.5.0`. The API loads the pinned model lazily from its Hugging Face cache. For a new machine without this snapshot, provision it once from the official Hub with the command below, then use the same cache offline. The weights are licensed CC BY-NC-SA 4.0. [Model card and weight license](https://huggingface.co/ProsusAI/finbert#model-weights-license)

```powershell
$env:HF_HUB_DISABLE_TELEMETRY = '1'
.\.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('ProsusAI/finbert', revision='0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031', allow_patterns=['*.json', 'vocab.txt', 'model.safetensors'])"
```

| Variable | Default |
| --- | --- |
| `MARKETPULSE_FINBERT_REVISION` | `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031` |
| `MARKETPULSE_FINBERT_BATCH_SIZE` | `8` |
| `MARKETPULSE_FINBERT_MAX_TOKENS` | `128` |
| `MARKETPULSE_SENTIMENT_MIN_SAMPLE` | `10` scored documents |

```powershell
$base = 'http://127.0.0.1:8000'
Invoke-RestMethod -Method Post "$base/api/analyze/MSFT"
Invoke-RestMethod "$base/api/sentiment/MSFT"
Invoke-RestMethod "$base/api/sentiment/MSFT/documents?status=scored&limit=10"
```

`POST /api/analyze/{ticker}?force=true` recomputes eligible records. Each analysis uses stored `sentiment_text` and never starts collection. All three routes accept inclusive `date_from` and `date_to` publication dates. Date filters exclude records with unknown publication dates. The documents route also accepts `source`, `status`, `label`, `limit`, and `offset`. `P(positive) − P(negative)` gives the sentiment score, and the highest class probability gives the model confidence.

The [French results](docs/rapport/RESULTATS_EXPERIMENTAUX.md) describe the real and synthetic experiments. The [capture index](docs/rapport/INDEX_CAPTURES.md) documents the exact database and commands for reproduction.

## Run the adaptive workflow

LangGraph `1.2.25` coordinates the existing collectors and FinBERT through explicit rules. Runs default to `cached_only` and can score eligible stored text on CPU when predictions are missing. `automatic` permits collection when coverage is low. `refresh=true` requests one initial collection round in automatic mode while reusing valid predictions. At most two rounds can occur. The second queries GDELT by recency only after a successful initial GDELT response and insufficient eligible coverage. A rate limit stops that source for the run and preserves its cooldown across requests.

```powershell
$base = 'http://127.0.0.1:8000'
$run = Invoke-RestMethod -Method Post "$base/api/agent/run/MSFT?collection_mode=cached_only&lookback_days=45&max_documents=25"
$run.evidence_quality
$run.trace | Format-Table node,decision,reason -Wrap
Invoke-RestMethod "$base/api/agent/runs/$($run.run_id)"
Invoke-RestMethod "$base/api/agent/runs?ticker=MSFT&limit=10&offset=0"
```

`lookback_days` accepts 1–90 days and `max_documents` accepts 1–50. The window uses publication time when known, then source observation time, then collection time. The limit caps the selected analysis sample and the number of candidates requested from each source per round. The response includes per-round source results, evidence quality, scored headlines, up to three context citations, and the persisted execution trace. The minimum sample uses `MARKETPULSE_SENTIMENT_MIN_SAMPLE`, which defaults to 10. An insufficient sample keeps any real scores and sets `status` to `insufficient_data`. When zero records score, sentiment is null.

Regenerate [the compiled Mermaid diagram](docs/agent-workflow.md) using `.\.venv\Scripts\python.exe -m backend.export_agent_graph`. Open it in VS Code's Markdown preview with `Ctrl+Shift+V`. The [capture index](docs/rapport/INDEX_CAPTURES.md#phase-4--orchestration-agentique) provides the Phase 4 database and reproduction commands. [VS Code Mermaid preview](https://code.visualstudio.com/docs/languages/markdown#_mermaid-diagram-rendering)

## Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Automated tests use synthetic fixtures and mocked network responses. The Phase 2 progress log includes separately executed live checks and their counts.

[Architecture](docs/ARCHITECTURE.md) · [Progress log](docs/PROGRESS.md)

## Synthesize historical evidence with Ollama

Use the installed Ollama server on loopback. If it is stopped, set `$env:OLLAMA_NO_CLOUD = '1'` and run `ollama serve` in its own PowerShell terminal. `ollama list` should show `qwen3:4b-instruct`. `.env.example` lists the model, temperature, context, output, timeout and concurrency defaults. Use a locally installed model tag for overrides.

```powershell
$base = 'http://127.0.0.1:8000'
$runId = '2386bfba-dab9-4b14-8fda-e876f1aa71ad'
$report = Invoke-RestMethod -Method Post "$base/api/reports/generate/${runId}?language=fr"
Invoke-RestMethod "$base/api/reports/$($report.report_id)"
Invoke-RestMethod "$base/api/reports?ticker=MSFT&limit=10"
```

Use the verified Phase 5 database for the historical run ID. The [capture index](docs/rapport/INDEX_CAPTURES.md#phase-5--synthèse-locale) gives the exact configuration and a compact terminal view. English is selectable with `language=en`. Use `regenerate=true` to create a new version. A fresh agent run can opt into synthesis with `synthesize=true`; standard agent requests keep their original response. Cached-only mode continues to prohibit news collection. The report keeps its own generation and validation statuses and preserves the original run and evidence period.

[Guide de compréhension](docs/GUIDE_COMPREHENSION.md) · [Ordre de lecture du code](docs/ORDRE_LECTURE_CODE.md)
