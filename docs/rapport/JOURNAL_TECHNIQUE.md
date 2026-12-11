# Technical journal

## December 3, 2026 · Phase 3

- The verified Windows machine used Python 3.11.9, an Intel Core i5-11400H, and 15.84 GiB usable RAM. `nvidia-smi` detected a GeForce RTX 3050 Ti Laptop with 4,096 MiB. The installed PyTorch build used CPU and reported no CUDA runtime.
- Imports verified PyTorch `2.15.0+cpu`, Transformers `5.25.1`, safetensors `0.8.0`, and `huggingface-hub` `2.5.0`. The local snapshot already contained a 437,965,908-byte safetensors file and tokenizer files. This phase reused installed dependencies and weights.
- Inference used revision `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`, the model's label mapping, a 128-token limit, and eight-text batches. A per-process lock guards initial model loading. The results used local `HF_HUB_OFFLINE=1` inference. [CC BY-NC-SA 4.0 weights](https://huggingface.co/ProsusAI/finbert#model-weights-license)
- SQLite stores class probabilities and the SHA-256 of `sentiment_text`. Prediction identity combines document, model, revision, and input hash. Aggregation reads only valid results for the active text, revision and token limit. A forced analysis updates the same identity.
- `data/phase2-1-verification/20261203T153916179564Z/live.sqlite3` was opened read-only to create `data/phase3-verification/finbert.sqlite3`. The HTTP check used the copy. Automated tests simulated inference. Synthetic statements, real headlines, and HTTP measurements were verified separately. [Experimental results](RESULTATS_EXPERIMENTAUX.md)

## December 3, 2026 · Phase 4

- LangGraph `1.2.25` was installed. `pip check` passed and all 41 reference tests passed before changes.
- `StateGraph` injects services through its context and uses a typed state. Cached-only is the default. An automatic run can perform one initial collection round and one GDELT recency follow-up after a healthy initial response if coverage remains low.
- Existing clients retain timeouts, request cadence and retry budgets. An HTTP 429 ends that channel's attempt and applies `Retry-After` or the local cooldown. The trace records how the workflow continues with available evidence.
- `agent_runs` stores executions in `data/phase4-verification/agent.sqlite3`, backed up read-only from the Phase 3 database. Traces stay local and workflow execution disables LangSmith.
- The exported diagram comes from `get_graph().draw_mermaid()` on the compiled graph. VS Code 1.148.0 rendered it using its Markdown preview. [Screenshot index](INDEX_CAPTURES.md)

## December 7, 2026 · Phase 5

- On `main` at `5c9cd5d`, 49 reference tests passed before and after refactoring. OpenAPI was identical before adding synthesis. Cached HTTP requests reused five Microsoft predictions.
- Internal function annotations and the collector protocol were removed. Pydantic and FastAPI declarations, dataclass fields, and LangGraph context types stayed where the frameworks use them. HTTP clients and FinBERT kept their necessary state.
- A read-only SQLite backup from `data/phase4-verification/agent.sqlite3` created `data/phase5-verification/synthesis.sqlite3`. The historical Microsoft run retains the original period. Ollama `0.40.21` used the installed `qwen3:4b-instruct` GGUF `Q4_K_M` weights. [Ollama model](https://ollama.com/library/qwen3:4b-instruct)
- Historical generation reopens the saved evidence. A fresh optional synthesis path stores evidence first, then requests JSON. Python validates identifiers, copies source URLs and verified statistics, and permits one repair. The selected French report passed on the first final-prompt attempt. The model saw figures under `display_only` and Python attached the statistics. Two claims cited saved evidence. Tesla skipped synthesis. The terminal formatter retrieved capture 11 from port 8000. [Experimental results](RESULTATS_EXPERIMENTAUX.md)

## December 7, 2026 · Phase 6

- Backed up the Phase 5 SQLite database read-only to `data/phase6-verification/dashboard.sqlite3`. English became the default for local generation and the historical French reports preserved their original language and rows.
- The English synthesis prompt reserves exact figures for backend fields, keeps evidence conditions in the prompt, and constrains citation IDs in the JSON schema. Local generation validated report `67b34978-f110-4122-8e2f-c223506c9306` against the original Microsoft period. Manual inspection documented remaining unsupported interpretations.
- Built the dark local dashboard with Next.js `16.5.1`, React `19.3.1`, TypeScript `5.9.3`, Tailwind `4.3.3`, Recharts `3.11.3`, Lucide React `1.88.0`, and two components generated through the official shadcn CLI. Production browser testing covered the five routes, real data, responsive layouts and service failures. [Experimental results](RESULTATS_EXPERIMENTAUX.md)
- Adopted English for technical and academic documentation, screenshots, the final report and the defense presentation. Historical findings and original model output remain attributed to the language and settings of each experiment. [Screenshot index](INDEX_CAPTURES.md)

## December 7, 2026 · Phase 6.1

- Reviewed the existing interface in Edge and recorded a clean baseline. Used a SQLite backup at `data/phase6-1-verification/dashboard.sqlite3` for browser verification and preserved both prior-phase databases.
- Adopted Motion for React `15.0.1`, `next-themes` `0.4.6`, packaged Geist `1.9.2`, and the official shadcn primitives used by the UI. The sidebar's generated skeleton uses a deterministic width and mobile detection uses `useSyncExternalStore` for React lint and hydration compatibility.
- Chart fills inherit theme tokens. Loading appears during real pending reads or requests. Submission guards prevent simultaneous requests and the operation timer shows elapsed time. Architecture animations are educational and the historical examples use actual saved evidence. [Architecture](../ARCHITECTURE.md)

## December 7, 2026 · Final architecture figure

- The final report uses capture 08b, rendered from the current compiled LangGraph workflow. It shows evidence preparation, optional local synthesis from a new or saved run, and report validation, repair and finalization. Capture 08 documents the original Phase 4 workflow. [Screenshot index](INDEX_CAPTURES.md#final-architecture--compiled-langgraph-workflow)

## December 10, 2026 · Phase 7

- Backed up the Phase 6 SQLite database through a read-only connection. Compared each historical row against the evaluation copy and verified all 21 screenshots byte for byte against the repository baseline.
- Parsed the pinned SEntFiN CSV's single-entity annotations before sampling. The classifier used its installed CPU weights. Three local workflow cases used the production graph and two controlled cases simulated GDELT and Ollama failures.
- Preserved the first and repaired Ollama responses for all five requests using frozen Microsoft evidence. Qwen3 accepted one report on the first pass and rejected four after repair.
- Used matched production routes for cache timings and reused the one accepted generation already recorded in the synthesis experiment. Exported three scientific figures. [Evaluation procedures](../../evaluation/README.md) · [Recorded results](../../evaluation/RESULTS.md)
- Finalized the AI-assisted human review and verified the completed worksheet against its saved metrics. All 15 entries had judgments and comments. The review covered three unique cited headlines, with three exact claim texts each appearing twice. The recorded judgments were ten supported, four partially supported and one unsupported. Rendered the additional factual-grounding figure from the saved metrics. [Completed worksheet](../../data/phase7-evaluation/results/claim_annotation.csv) · [Final interpretation](../../evaluation/RESULTS.md#claim-level-factual-grounding)

## December 11, 2026 · Phase 7.1

- Reviewed X access rules and audited the pinned Selenium source. Ran the offline parser and wrapper checks and two upstream fake-driver tests. The access gate ended the live evaluation before any profile requests. Verified the existing cached-only API on a separate SQLite backup. [Feasibility and verification](PHASE_7_1_SOURCE_FEASIBILITY.md)

## December 11, 2026 · Phase 7.3

- Pinned four Webz.io weekly research archives and retained only headline metadata after date, source, relevance and eligibility screening. The import inserted 50 on its first pass and zero on its second. Kept the source archives and SQLite verification copies local.
- Reused the existing graph with a frozen UTC window and source isolation. Real CPU inference scored all 50 items across the five companies. One local NVIDIA report passed after repair. The browser verified the historical scope, 31 reused NVIDIA predictions and report citations against a separate copy. [Measurements and reproduction](PHASE_7_3_HISTORICAL_ANALYSIS.md)
