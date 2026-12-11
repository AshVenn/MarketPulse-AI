# MarketPulse AI project instructions

MarketPulse AI is a six-day academic project. Deliver a functional MVP with reproducible evaluation, traceable citations, and clear limitations.

## Permanent project language

- Use English throughout the application, Qwen3's default financial analysis, comments, docstrings, technical documentation, and study guides.
- Use English for academic documentation, screenshot captions, the final report, the final presentation, and defense preparation. Preserve historical evidence in its original language, including saved French reports, source headlines, quotations, and screenshots.
- Separate real inference from mocked tests and historical evidence from new collection. Record measured results. Structural validation checks references and format. Review factual support separately.

## Objectives and architecture

- Collect company news through independent adapters for Google News RSS, Yahoo Finance RSS, and the GDELT DOC API using HTTPX and Feedparser. Enable a source only when its terms permit the intended use.
- Require authorized access before testing or enabling Twitter/X publisher collection. Phase 7.1 found no authorized zero-cost path for the proposed Selenium collector. Keep the existing source set until a permitted alternative is verified.
- Normalize, filter, and deduplicate articles while preserving source, publication date, and original URL for citations.
- Score financial sentiment locally with pretrained `ProsusAI/finbert` through Hugging Face Transformers and PyTorch. Reuse the Phase 3 aggregation service for company, date, and source metrics.
- Identify conflicting coverage and emerging trends while retaining the supporting articles and uncertainty.
- Use local LangGraph to coordinate collection, scoring, and evidence preparation. Default to cached-only. Automatic runs can perform one initial round and one GDELT follow-up after a healthy first response. Skip a rate-limited source and keep traces in SQLite.
- Generate evidence-based reports with local Ollama using `qwen3:4b-instruct` initially. Make the model configurable through the environment so users can select a smaller local model. Validate citations against collected articles.
- Serve results through a FastAPI and Pydantic API backed by SQLite through SQLAlchemy. Keep source adapters, analytical services, workflow orchestration, and HTTP routes in separate packages under `backend/app`.
- Build the interactive dashboard with Next.js, TypeScript, Tailwind CSS, shadcn/ui, and Recharts.
- Evaluate sentiment performance and report reliability using documented datasets, methods, and observed results. Measure both citation validity and whether citations support the claims.

## Development constraints

- The non-commercial academic MVP has a strict $0 budget. All runtime components must be free of charge. Run the API, dashboard, inference, workflow, and SQLite persistence locally. Exclude paid APIs and cloud services, commercial LLM API keys, trial credits, and paid service integrations.
- Use LangGraph without LangSmith or hosted tracing. Disable optional external telemetry where supported, keep Ollama in local-only mode, and use local logging.
- Use free public feeds and APIs within their applicable terms and rate limits. Record source failures and show partial coverage when evidence remains. If sources are unavailable, report missing evidence without fabricating records or citations. If Ollama is unavailable, return existing data with a clear synthesis-unavailable status.
- Document model and weight licenses, source terms and attribution, local hardware requirements, and known limits. Verify CPU-only performance and the smaller-model option during the relevant phases.
- Work directly in the repository. Prioritize the MVP and keep the code modular, typed, and readable.
- Prefer ordinary, readable Python and functions for operations without persistent state. Retain annotations needed by FastAPI, Pydantic, LangGraph, or dataclass fields. Avoid premature optimization and keep the code explainable at Master's level.
- Preserve existing behavior and test assertions. Prefer readable React components and concise English explanations of non-obvious AI and business logic. Keep dependency additions tied to implementation needs.
- Use shared semantic tokens for light and dark themes, accessible controls, and reduced-motion preferences. Treat loading shapes, completed trace animations, and architecture path animations as presentation of actual request state or labeled educational diagrams.
- Use Windows PowerShell and `.venv/Scripts/python.exe` with Python 3.11. Run pip as `python -m pip`. Verify native dependency imports and leave Windows security settings alone. `sqlite3` and standard Python are fallbacks if native packages become unavailable.
- Keep credentials in environment variables. Commit only example configuration. Apply appropriate error handling and logging.
- Avoid destructive operations, authentication, Kubernetes, unnecessary packages, and extra services.
- Execute and document verification. Record observed results, technical decisions, and blockers in `docs/PROGRESS.md`. Use [the architecture document](docs/ARCHITECTURE.md) for component details.
- For each completed phase, document actual results and provide reproducible commands for the essential screenshots in the final English academic report. Preserve historical reports and screenshots. Never fabricate evidence or present translations as fresh model output.
- Run FinBERT on CPU with pinned local safetensors. Pass only eligible nonempty `sentiment_text` to the classifier and keep SEC EDGAR records context-only.
- The backend covers ingestion, sentiment analysis, adaptive rule-based orchestration, and local synthesis. Reuse the installed Ollama model and historical evidence. Keep verified figures and source URLs under application control.

## Six-day roadmap

| Day | Milestone |
| --- | --- |
| 1 | Initialize the backend and begin multi-source ingestion after the Phase 1 foundation |
| 2 | Integrate FinBERT, sentiment scoring, aggregation, and persistence |
| 3 | Add LangGraph orchestration, adaptive search, and LLM synthesis |
| 4 | Implement and integrate the interactive dashboard |
| 5 | Evaluate models and reports, test robustness, and refine the implementation |
| 6 | Complete integration, documentation, and demonstration preparation |
