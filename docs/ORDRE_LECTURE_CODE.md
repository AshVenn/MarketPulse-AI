# Source code reading order

Start with the evidence and follow it through storage, generation, and presentation. Backend paths below are relative to `backend/app` unless indicated.

## Essential AI and backend logic

| File | What to follow |
| --- | --- |
| `collectors/gdelt.py`, `collectors/sec_edgar.py`, `collectors/base.py` | Company search terms and collection options enter the adapters. Follow HTTP timing, source responses, and the difference between headlines and filing metadata. |
| `services/collection.py`, `services/preprocessing.py` | Start at `normalize_article`. Follow relevance, canonical URLs, eligibility and provenance. |
| `services/finbert.py`, `services/sentiment.py` | Follow `prediction_from_probabilities`, `score_records`, and `summarize`. Understand logits, softmax, prediction reuse, signed score, and coverage. |
| `agents/state.py`, `agents/workflow.py` | Read `build_graph`, then the routing functions. Connect state, paced collection, cached scoring and evidence preparation to recorded trace entries. |
| `services/synthesis.py`, `services/ollama.py`, `agents/synthesis_nodes.py` | Follow `build_prompt`, `validate_synthesis`, and `finalize_report`. Identify what Qwen3 receives, where the repair is bounded, and where verified statistics and citations are attached. |

## Database and API infrastructure

| File | What to follow |
| --- | --- |
| `main.py`, `config.py`, `database.py` | `create_app` binds routes to services. `initialize_database` creates tables and enables foreign keys. |
| `news_repository.py`, `sentiment_repository.py` | Follow article deduplication, source observations, the identity of a valid prediction, and preserved scores. |
| `agents/repository.py`, `report_repository.py` | Follow run snapshots, report history, validated cache selection, SQLite transactions, and report foreign keys. |
| `api/news.py`, `api/sentiment.py`, `api/agent.py`, `api/reports.py` | Map HTTP methods and validated query options to collection, scoring, run, and report calls. |

## Frontend application logic

| File | What to follow |
| --- | --- |
| `frontend/lib/api.ts`, `frontend/lib/use-api.ts` | API interfaces, Fetch, cancellation and visible error messages. |
| `frontend/app/page.tsx`, `frontend/app/news/page.tsx` | Select a company, read the saved evidence and document pages, and turn returned label counts into a donut chart. |
| `frontend/app/agent/page.tsx`, `frontend/components/trace.tsx` | Send the actual workflow options and render only the nodes returned by the backend. |
| `frontend/app/reports/page.tsx` | Choose a saved run, request English output and show verified figures, model prose and original citation links. |
| `frontend/components/providers.tsx`, `frontend/components/shell.tsx`, `frontend/app/globals.css` | Follow theme persistence, semantic palette variables, and the responsive navigation rail. |
| `frontend/components/motion.tsx`, `frontend/components/loading.tsx` | Understand transitions, actual fetch state, elapsed time, and reduced motion. |
| `frontend/lib/architecture.ts`, `frontend/app/architecture/page.tsx` | Follow the chapter records, IntersectionObserver, SVG graph, and read-only historical examples. |

## Verification and testing

For historical analysis, read `scripts/prepare_historical_news.py` and `scripts/import_historical_news.py` first. Then follow `AnalysisWindow` in `agents/schemas.py`, `scoped_records` in the workflow and `historical_provenance` in the news repository. The backend fixture tests live in `backend/tests/test_historical_analysis.py`.

For the Phase 7.1 access decision and offline verifier, see the [Twitter/X source feasibility record](rapport/PHASE_7_1_SOURCE_FEASIBILITY.md). The production collector reading order remains GDELT and SEC EDGAR.

- `backend/tests/test_agent.py` and `backend/tests/test_reports.py` exercise workflow routing and report validation with controlled HTTP and model replies.
- `backend/verify_finbert.py` reproduces the CPU experiments and read-only SQLite backup. `backend/verify_synthesis.py` displays stored or newly generated reports.
- `frontend/tests/presentation.test.mjs` checks presentation boundaries. Compare automated checks with the real API, model, and browser experiments in [the results](rapport/RESULTATS_EXPERIMENTAUX.md).

## Configuration and defense preparation

`.env.example` and `frontend/.env.example` describe local overrides. `backend/export_agent_graph.py` exports the real workflow. For the defense, master collection eligibility, FinBERT scoring, the LangGraph branches, prompt and citation validation, and the request in `frontend/app/reports/page.tsx`. [Concept guide](GUIDE_COMPREHENSION.md)
