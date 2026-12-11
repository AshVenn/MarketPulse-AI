# MarketPulse AI architecture

The non-commercial academic MVP has a strict $0 budget. The backend, frontend, open-source LangGraph workflow, model inference, and SQLite storage run on the user's machine. External dependencies are limited to free distribution channels and permitted public news sources. The MVP excludes commercial LLM keys, paid APIs and cloud services, hosted tracing, and trial credits.

## Phase 1 foundation

| Module | Responsibility |
| --- | --- |
| `backend/app/main.py` | Create FastAPI, register CORS and routes, and manage database startup and shutdown |
| `backend/app/config.py` | Validate environment configuration and resolve relative database paths from the project root |
| `backend/app/database.py` | Initialize the SQLite file, enable write-ahead logging, and construct the SQLAlchemy Core engine |
| `backend/app/api/health.py` and `backend/app/schemas.py` | Return the typed `GET /health` response |
| `backend/tests/` | Exercise HTTP routes, application startup, CORS, configuration, and SQLite transaction behavior |

Application startup fails if SQLite initialization fails. The health endpoint reports application liveness after startup. SQLite enforces foreign keys on each connection. The engine uses `NullPool` so connections close when their contexts exit.

## Phase 2 collection

| Module | Responsibility |
| --- | --- |
| `companies.py` | Configurable ticker registry with precise aliases, context terms for ambiguous names, and optional SEC CIKs |
| `collectors/` | Common async interface and independent adapters. HTTPX uses per-source pacing, timeouts, bounded exponential backoff, and `Retry-After`. Feedparser handles RSS test fixtures. |
| `services/preprocessing.py` and `services/collection.py` | Normalize and validate metadata, check lookback and relevance, isolate source failures, and report collection counts |
| `news_repository.py` | Persist canonical articles and source observations, deduplicate across runs, and paginate by ticker and provenance channel |
| `api/news.py` | Expose the registry, on-demand collection, and the stored-news API through OpenAPI |

Each collection runs its source adapters concurrently. GDELT requests are spaced at least 5.2 seconds apart per backend process based on its advertised five-second minimum. EDGAR requests are spaced at least half a second apart. With multiple backend processes, keep their combined rate within source limits. HTTP 429 and transient server failures use bounded retries. If a long cooldown is requested, the collector surfaces a source error and retains the cooldown for subsequent requests.

The service cleans HTML and normalizes Unicode and whitespace. It removes known tracking parameters and fragments while preserving meaningful query parameters. Ambiguous names require company context or an explicit ticker reference. Product-only headlines require business or market context. Exact canonical URLs match within the same ticker. Exact normalized titles of at least five words can also match when dates are within 24 hours. With a missing date, title matches require the same known publisher and different channels. The pipeline does not use fuzzy matching or fetch article pages to resolve links.

SQLite initializes `articles` and `article_observations` at startup. Each write transaction reserves the SQLite writer before checking for duplicate evidence. The initial ID is a SHA-256 hash of ticker and canonical URL. The representative can favor a direct or better-dated observation without changing its ID. A later observation that links two existing groups consolidates evidence under one existing ID. Stored source filters match any observation. The API exposes plain-text metadata and citations. Publication dates remain nullable. GDELT `seendate` is index time and is used as a lookback fallback. Records with neither date can be retained with an unknown publication date.

## Application data flow

1. Enabled source adapters in `collectors/` fetch GDELT titles and SEC EDGAR metadata. Preserve source URLs and provenance during normalization.
2. Functions in `services/` filter coverage by company, deduplicate articles, and run `ProsusAI/finbert` locally through Transformers and PyTorch. Persist articles and predictions in SQLite so aggregate results can be reconstructed.
3. Aggregate predictions across company, date, and source. Retain article-level evidence and distinguish opposing sentiment from conflicting factual claims.
4. The open-source LangGraph library coordinates retrieval, scoring, aggregation, and preparation of structured evidence in `agents/`. The workflow branches on coverage and source availability. [LangGraph MIT license](https://github.com/langchain-ai/langgraph/blob/main/LICENSE)
5. Ollama serves Qwen3 on loopback. The optional report branch uses evidence from a saved run and resolves validated citation IDs to stored URLs.
6. A local Next.js dashboard consumes the API and presents stored sentiment, source coverage, workflow history, and cited reports. The scientific evaluation will measure labels and claim support separately.

## Phase 3 local sentiment

`services/finbert.py` resolves the configured immutable commit to an existing cache snapshot, then initializes `AutoTokenizer` and `AutoModelForSequenceClassification` under a process lock. The snapshot defaults to `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`. Loading uses safetensors, CPU, and `trust_remote_code=False`. Evaluation mode and `torch.inference_mode()` are applied. Batches default to 8 with padding and truncation at 128 tokens. Softmax probabilities are mapped by `id2label`. The score is `P(positive) − P(negative)` and confidence is the maximum probability. The latter is a model output and does not establish correctness. [ProsusAI model card](https://huggingface.co/ProsusAI/finbert)

The sentiment service accepts eligible nonempty `sentiment_text` and excludes EDGAR at the input boundary. SQLite adds a `sentiment_predictions` table with a foreign key to the article and a key consisting of document ID, model name, revision and SHA-256 of the exact input. Reads match the current text, model and token limit. A normal rerun reuses a current score. A forced successful rerun updates it, and a failed attempt preserves a current successful score. A write transaction rechecks the article's current text before persisting. Context-only, unscored, failed, and scored documents are distinct. A scored document can have the `neutral` label.

`POST /api/analyze/{ticker}` runs in FastAPI's worker thread pool without starting external collection. `GET /api/sentiment/{ticker}` returns statistics and `GET /api/sentiment/{ticker}/documents` exposes individual statuses, predictions and source attribution. Date filters use known UTC publication dates and exclude unknown ones when a bound is supplied. Global metrics count each unique scored article once, while source groups count it once in each distinct provenance channel. Publisher groups use the representative publisher. Coverage divides scored documents by eligible documents when the latter count is nonzero. Zero scored documents produce `insufficient_data` and null sentiment, confidence and label percentages. The threshold of ten scores is a configurable presentation heuristic.

## Phase 4 adaptive rule-based workflow

The final report figure shows the full compiled workflow, including the optional synthesis and saved-run entry paths added in Phase 5. [Final LangGraph figure](rapport/captures/04_orchestration_agentique/08b_graphe_langgraph_current.png)

`agents/workflow.py` compiles a LangGraph `StateGraph` 1.2.25. Its `TypedDict` holds the request and evidence period, run identifier, coverage counts, attempted document IDs, round reports and source failures, current aggregate and evidence quality, bounded citation records, warnings, trace and final status. Runtime services enter through the graph context. The graph keeps article records transient and saves a compact completed response. [Compiled graph export](agent-workflow.md)

| Node | Role and routing |
| --- | --- |
| `inspect_data` | Apply the lookback using publication, first-seen, or collection time. Prefer eligible recent records within the request cap. Reuse predictions whose text, revision, and token limit match. In automatic mode, collect once if eligible coverage falls below `min(minimum_sample, max_documents)` or refresh was requested. If collection is unnecessary and current scores meet that target, aggregate the cache. Score missing predictions when the target remains unmet. |
| `collect` | Query only enabled sources through the existing collection service, then inspect storage again. |
| `analyze_sentiment` | Use the existing FinBERT scorer for in-scope eligible records lacking a current prediction. Track attempted IDs to avoid rescoring within one run. A missing model leaves available scores usable. |
| `aggregate` | Reuse Phase 3 statistics. Keep citation metadata for scored headlines and up to three distinct context records. |
| `assess_evidence` | Inspect label disagreement, sample size, dated coverage, publisher counts, source availability and failures. When a successful first GDELT round left coverage below target, allow one recency-ranked follow-up. Otherwise prepare the final evidence. |
| `collect_follow_up` | Query only GDELT with the same company terms and period ranked by recency, then inspect again. |
| `prepare_evidence` | Package the aggregate, citations and limitations. Mark the run `insufficient_data` below the configured sample threshold, `partial` when coverage meets that threshold but an operational issue occurred, and `completed` otherwise. |

Cached-only mode makes zero collection requests. Automatic runs have a two-round ceiling and the combined graph has a LangGraph recursion limit of 24. HTTP pacing, timeouts, and transient retry budgets remain in the source clients. HTTP 429 ends the agent's current source attempt immediately, applies the cooldown or `Retry-After`, and suppresses any GDELT follow-up in that run. The SEC channel supplies contextual metadata. Source diversity and opposing labels describe the evidence sample and do not establish reliability or factual contradiction.

The API awaits the graph in the request. HTTP collectors are async, and synchronous SQLite and CPU nodes execute through worker threads. `agent_runs` stores a UUID, ticker, start time, request, aggregate, short evidence records, warnings and timed node traces in a single local SQLite transaction. Trace entries include node timing, decision, reason, counts and errors. `GET /api/agent/runs/{run_id}` retrieves the full snapshot. `GET /api/agent/runs` returns paginated headers with an optional ticker filter. LangSmith tracing is explicitly disabled during execution.

## Models and hardware

| Model | Planned use | License and package size |
| --- | --- | --- |
| `ProsusAI/finbert` | Default local classifier for positive, neutral, and negative sentiment in English financial text | Weights are CC BY-NC-SA 4.0. Attribute the weights and apply ShareAlike when distributing adaptations. The separate Prosus code repository uses Apache 2.0. The published safetensors file is 438 MB. [Model card](https://huggingface.co/ProsusAI/finbert#model-weights-license) · [Model files](https://huggingface.co/ProsusAI/finbert/tree/main) · [Code license](https://github.com/ProsusAI/finBERT/blob/master/LICENSE) |
| `qwen3:4b-instruct` | Initial local synthesis model | Apache 2.0. Ollama lists the quantized package at 2.5 GB. [Ollama model entry](https://ollama.com/library/qwen3:4b-instruct) |
| `qwen3:1.7b` | Optional smaller local synthesis model | Apache 2.0. Ollama lists the quantized package at 1.4 GB. [Ollama model entry](https://ollama.com/library/qwen3:1.7b) |

Plan for CPU-only inference on the Windows development machine, with GPU acceleration optional. Use 16 GB of system RAM as a planning target for concurrent services. Reserve several additional gigabytes beyond the model downloads for dependencies, caches, and data. Model download size is distinct from runtime memory use. Prompt length and concurrency affect memory and latency. The RAM target is unbenchmarked and should be checked during model integration. On memory-constrained hardware, use shorter prompts and the smaller Ollama model, then measure latency and citation quality separately.

## Local model configuration and telemetry

`MARKETPULSE_OLLAMA_MODEL` defaults to `qwen3:4b-instruct`, and `MARKETPULSE_OLLAMA_BASE_URL` defaults to `http://127.0.0.1:11434`. The HTTP client accepts a loopback base URL and uses an installed model. Set `OLLAMA_NO_CLOUD=1` in the Ollama process environment. FinBERT uses its pinned local cache snapshot and disables Hugging Face telemetry. [Ollama local-only configuration](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)

Use local logs and no LangSmith credentials. Set `LANGSMITH_TRACING=false` for workflow runs, `HF_HUB_DISABLE_TELEMETRY=1` for model setup and inference, and `NEXT_TELEMETRY_DISABLED=1` for dashboard commands. Disable any other optional external telemetry the selected dependencies expose. [LangSmith tracing settings](https://docs.langchain.com/langsmith/trace-without-env-vars) · [Hugging Face telemetry settings](https://huggingface.co/docs/huggingface_hub/package_reference/environment_variables#hfhubdisabletelemetry) · [Next.js telemetry](https://nextjs.org/telemetry)

## Phase 7.3 historical evidence path

The historical CSV importer reuses company relevance, headline eligibility, canonical URL handling and the SQLite document repository. A keyed `historical_provenance` table links each imported article to its dataset, upstream identifier and publication date. Historical identity matching stays within its own source channel. A date-only record has a null publication timestamp and retains its supplied date.

The live workflow keeps its current-time lookback and external collection settings. The historical workflow forces cached-only, uses an inclusive UTC calendar window ending on the selected past date, and excludes live evidence at retrieval. Both paths reuse the same FinBERT and LangGraph nodes. Saved runs carry their mode, reference date and window. Historical synthesis uses the saved evidence package, adds temporal context to the production prompt, and keeps the existing run-scoped report cache and validation. [Implementation and verification](rapport/PHASE_7_3_HISTORICAL_ANALYSIS.md)

## Phase 5 local report synthesis

The backend keeps its collection, sentiment, orchestration, and API modules. Ordinary Python functions implement the transformations. FastAPI and Pydantic retain public request and response declarations, dataclasses keep meaningful fields, and LangGraph retains its state keys and runtime context annotation for injection.

The compiled graph can enter synthesis from a historical run or after persisting a new run requested with `synthesize=true`. `generate_synthesis` prepares the request, checks the local model digest, and looks up a matching report. `validate_synthesis` checks the draft and allows a single repair before finalization. Empty scored evidence yields a saved skipped report. The async HTTP client uses one generation slot by default, a short connection timeout, no streaming, and `think=false`. [Ollama chat API](https://docs.ollama.com/api/chat)

The system message defines the task and the user message contains untrusted evidence JSON. A conservative byte budget preserves limitations and reserves space for repair and generation. Evidence IDs map to the specific documents supplied to the model. Validation rejects malformed or truncated drafts, unknown IDs, inconsistent citation lists, URLs, and generated numeric prose. Python attaches original evidence limitations, exact aggregate statistics, and citation URLs. These controls verify structure and reference identity. Assessing whether a claim is supported by a title requires human review.

`reports` stores a SQLite result snapshot and references `agent_runs.run_id`. Reuse includes the run, language, prompt evidence, model digest, and generation settings. Existing explicit French requests preserve compatible Phase 5 cache keys. A forced request adds a new report. Ollama failures return a synthesis status while the original run, aggregate, and documents remain readable.

## Phase 6 dashboard and English synthesis

Next.js serves a local App Router application. Native Fetch requests use `NEXT_PUBLIC_API_URL`. FastAPI restricts CORS to the configured origins, which default to `localhost:3000` and `127.0.0.1:3000`. The dashboard formats actual API values. Null scores and publication dates remain missing, and unknown publication dates never produce a time-series point.

| Page | API reads and actions |
| --- | --- |
| Overview | Company registry, saved agent history and evidence, latest validated English report, and stored sentiment when no saved run is available. |
| Market News | Paginated `/api/sentiment/{ticker}/documents`, with server filters for source, status and label. Search applies to the returned page. |
| AI Agent | Agent history and run detail, report summaries filtered by run, and `/api/agent/run/{ticker}` for actual workflow execution. |
| Intelligence Reports | Filtered report history, report detail, agent history, and `/api/reports/generate/{run_id}?language=en`. |
| Architecture | Frontend explanation of the actual components, with a link to the backend's OpenAPI interface. |

English is the default for new reports. The English prompt receives screened headlines, labels and evidence conditions. The backend reserves exact numbers and dates for the report's verified fields. Ollama's English JSON schema limits citation identifiers to the supplied evidence and Python checks them again. Report history can filter by language, validation flag, or run ID without changing stored rows. The application retains an explicit French API option and identifies historical French output in report history.

## Phase 6.1 frontend presentation layer

`components/providers.tsx` initializes `next-themes` and Motion's reduced-motion policy. Semantic CSS variables in `app/globals.css` define both palettes, including Radix surfaces, chart colors and warning colors. The sidebar uses shadcn's desktop icon rail and mobile Sheet. The application keeps the existing FastAPI client and company selection paths.

`components/loading.tsx` maps skeletons to the route and current data request. An operation timer reports elapsed wall time while submission is disabled. Agent timelines are recorded results and expand to show backend counts and timestamps. Report evidence dialogs join selected citations to the saved run by document ID when a prediction is available. The print layout retains citations and limitations.

The architecture route uses nine ordered chapters and an IntersectionObserver to set the active stage. The SVG map presents the chapter sequence and shared SQLite access. The LangGraph chapter shows a separately labeled recorded cached trace and a possible automatic branch. The route makes read-only requests for the designated historical run and report. Diagram packets are educational illustrations. The layout removes sticky positioning on small screens and disables decorative travel with reduced motion.

### MarketPulse AI brand assets

`frontend/public/brand/` contains lossless WebP derivatives of the supplied light and dark wordmarks and symbols. The variants are named for the application theme. `components/brand.tsx` renders fixed-size, decorative marks with accessible names supplied by the surrounding controls. The existing theme class selects both the image and palette. Expanded and mobile navigation show the wordmark. The compact rail, report header, and processing states use the symbol. The architecture introduction incorporates the symbol into its educational flow illustration.

The sampled anchors are navy `#061325`, blue `#146AF2`, cyan `#00C5EE`, and white `#FFFFFF`. `frontend/app/globals.css` applies contrast-adjusted blue actions, cyan system accents, and navy-derived surfaces in both themes. Financial sentiment retains green, red, and gray. Evidence warnings use amber. The supplied application tile provides the 16 and 32 pixel favicon entries, 180 and 192 pixel device icons, and its native 299 pixel version. The source images remain intact.

## Public sources and failure handling

Phase 7.1 stopped at the access gate for Twitter/X. The Selenium-based candidate has no registered source adapter, settings or dashboard representation. GDELT and SEC EDGAR remain the enabled channels. A future authorized dated feed would preserve original publication time separately from source observation and collection time. [Source feasibility and design constraints](rapport/PHASE_7_1_SOURCE_FEASIBILITY.md)

| Source | Endpoint and access decision |
| --- | --- |
| Google News RSS | `https://news.google.com/rss/search`. The diagnostic response was HTTP 200 RSS 2.0, but its notice restricts the feed to personal feed readers and the site's automated-access rules disallow this path. The adapter returns `disabled` and its parser is tested with fixtures. [Google terms](https://policies.google.com/terms) · [Robots rules](https://news.google.com/robots.txt) |
| Yahoo Finance RSS | `https://feeds.finance.yahoo.com/rss/2.0/headline`. The feed host's robots file disallows automated access and Yahoo terms restrict automation without prior permission. The adapter returns `disabled` without requesting the feed. Its parser is tested with fixtures. [Yahoo terms](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html?.intl=us&.lang=en-US) · [Robots rules](https://feeds.finance.yahoo.com/robots.txt) |
| GDELT DOC 2.0 API | `https://api.gdeltproject.org/api/v2/doc/doc` using `mode=artlist`, `format=json`, and `sourcelang:english`. Returns indexed article titles, publisher domains, links, and first-seen times. Cite GDELT and preserve the original publisher links. HTTP 429 can occur despite local pacing. [DOC API documentation](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) · [GDELT data terms](https://www.gdeltproject.org/about.html) |
| SEC EDGAR Submissions API | `https://data.sec.gov/submissions/CIK{cik}.json`. Free documented alternative for issuer disclosures. Uses `filings.recent`, selects current, quarterly, and annual reports, and links to each official filing index. Titles are labels derived from the filer, form, and accession. Acceptance timestamps are reported from SEC metadata. [API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) · [Fair access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) |

- Respect documented rate limits, honor `Retry-After` when supplied, and bound timeouts and retries. Keep source coverage visible by recording source-specific failures and timestamps.
- Continue with available evidence on partial failure. Label previously collected data with its collection time. When evidence is unavailable or insufficient, return that status and omit unsupported findings. Never fabricate articles, scores, or citations.
- If Ollama is unreachable, times out, or lacks the configured model, keep collected data and sentiment results available. Return an actionable synthesis-unavailable status without generating a substitute report or calling another service.
- Source coverage can vary across companies, periods, languages, and publishers. FinBERT measures sentiment in English text, and Qwen reports require citation validation against the original evidence.
