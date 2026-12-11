# Understanding MarketPulse AI

## 1. Project overview

MarketPulse AI tracks company coverage, classifies the tone of financial headlines, and summarizes evidence from a defined period. Headline sentiment measures the tone of the collected language. Company performance requires different evidence such as financial statements and operating data. Next.js presents results. FastAPI exposes operations, SQLite stores reproducible evidence, FinBERT classifies, LangGraph coordinates decisions, and Ollama runs Qwen3 locally. The system separates verified aggregates, model interpretations, and source limitations.

## 2. Multi-source data collection

`collectors/gdelt.py` searches for company headlines and links. `collectors/sec_edgar.py` obtains official filing metadata, kept as context. Google News and Yahoo Finance adapters remain disabled. `SourceHttpClient.get` in `collectors/base.py` controls delays, cadence, and retries. HTTP 429 applies the source cooldown or the application fallback. The agent can continue with evidence from available sources.

Phase 7.1 investigated Twitter/X as a way to add dated publisher evidence. The scraper read publication time in an offline fixture, but access authorization blocked a live trial. A future post source should filter on its original publication timestamp in UTC, exclude undated posts and retain provenance without double-counting repeated coverage. [Feasibility record](rapport/PHASE_7_1_SOURCE_FEASIBILITY.md)

`normalize_article` in `services/collection.py` cleans HTML, normalizes times, and canonicalizes URLs using `services/preprocessing.py`. It checks the collection period and company-specific relevance. `news_repository.py` deduplicates documents and preserves their source observations separately. Only eligible financial text reaches FinBERT, and `sentiment_repository.analysis_text` excludes SEC metadata. Provenance connects each document to its channel, publisher, and original URL. Observation time and publication time have separate fields.

## 3. FinBERT classification

FinBERT is a BERT encoder with a financial sentiment classification head. The tokenizer converts text to input IDs and builds an attention mask so padding can be ignored. The model returns three logits per headline. Softmax converts them to probabilities: `pᵢ = exp(zᵢ) / Σⱼ exp(zⱼ)`. `id2label` identifies which output is positive, negative, or neutral. The label is `argmax(p)`, confidence is `max(p)`, and `sentiment = P(positive) − P(negative)`. A neutral label can have a nonzero score.

```python
logits = model(**encoded).logits
probabilities = torch.softmax(logits, dim=-1).tolist()
```

`services/finbert.py` batches the inputs and uses CPU inference with pinned local safetensors. `services/sentiment.py` averages scores over distinct analyzed articles and computes coverage as analyzed documents divided by eligible documents. The prediction repository reuses scores with the same input hash, model revision, and token limit. Confidence summarizes the model's belief in one prediction. Accuracy measures agreement with labeled examples across a test set.

## 4. LangGraph orchestration

A node reads the state and returns updates. Edges define the next step and conditional edges choose a branch. `build_graph` in `agents/workflow.py` registers and compiles these nodes. `AgentState` declares state channels, and `Runtime[WorkflowContext]` supplies services at invocation. The exported graph comes from the compiled code. [Compiled graph](agent-workflow.md)

The historical Microsoft run took `inspect_data → aggregate → assess_evidence → prepare_evidence`. Inspection found five cached predictions. The aggregate counted three negative and two neutral headlines. The sample had five scores against a threshold of ten, so the graph recorded `insufficient_data` while retaining the mean and citations. In automatic mode the graph can use one initial collection round and one eligible GDELT follow-up. An HTTP 429 prevents a follow-up to that source. The graph ends after preparing evidence or after optional synthesis, then validation and at most one repair. These choices are deterministic Python rules.

## 5. Ollama and Qwen3

Ollama is the loopback inference runtime. Qwen3 is the model that generates text token by token. GGUF packages the weights and Q4_K_M quantization reduces storage and memory. Ollama can split weights and inference between RAM and VRAM. The context window bounds the combined input and generation space. Temperature changes sampling variability and `num_predict` caps output tokens. The application sends separate system instructions and user JSON to `/api/chat`.

```python
payload = {
    "model": settings.ollama_model, "messages": messages, "format": output_format,
    "stream": False, "think": False,
    "options": {"temperature": settings.ollama_temperature, "num_ctx": settings.ollama_num_ctx,
                "num_predict": settings.ollama_num_predict},
}
```

`build_prompt` limits the evidence by a conservative byte budget. Titles are untrusted data. The English prompt uses titles, labels and evidence conditions, while Python adds the exact statistics to the final report. `validate_synthesis` checks JSON fields, citation IDs, language markers, URLs, and detectable numerical prose. Python resolves URLs from the evidence and keeps mandatory limitations. The repair reuses the original evidence and includes the validation problem. Structural checks can miss unsupported interpretations, so readers should compare a claim with its cited headline.

Phase 5 produced historical French reports at 21.96 and 20.20 tokens/s in two warm runs. Phase 6 generated new English prose from the same Microsoft evidence. See the measured performance, original output, initial errors and evidence review in the [experimental results](rapport/RESULTATS_EXPERIMENTAUX.md).

## 6. SQLite and persistence

```mermaid
erDiagram
    articles ||--o{ article_observations : provenance
    articles ||--o{ sentiment_predictions : classification
    agent_runs ||--o{ reports : synthesis
```

`articles.id` identifies an article. Observation and prediction foreign keys reference it. `agent_runs.run_id` identifies the saved JSON snapshot of a workflow, including its original dates and evidence. `reports.report_id` identifies a report, and `reports.run_id` references that snapshot. Reuse applies to a matching validated report and accounts for the run, prompt evidence, language, model digest, and generation settings. Forced regeneration creates a separate row. SQLite integrity and foreign-key checks verify persistence after the experiments.

## 7. FastAPI and the local browser

GET reads companies, document predictions, saved runs, and reports. POST runs a workflow or creates a report from a saved run. FastAPI validates inputs against the same Pydantic models used to describe the OpenAPI schema. Swagger is at `/docs`. `api/agent.py`, `api/news.py`, `api/sentiment.py`, and `api/reports.py` define the API operations. CORS allows the configured local Next.js origins. Failed HTTP requests and unsuccessful report-validation statuses have separate representations.

## 8. Next.js dashboard

App Router maps `app/page.tsx`, `app/news/page.tsx`, `app/agent/page.tsx`, `app/reports/page.tsx`, and `app/architecture/page.tsx` to browser pages. TypeScript interfaces in `lib/api.ts` reflect the fields those pages consume. Native `fetch` handles the actual HTTP calls. `useApi` calls Fetch inside an effect and aborts a read when its selection changes. React state controls selection, forms, pagination, and submission status. The overview's Recharts donut uses the backend's three class counts. The reports page links citation IDs to source entries. The agent page renders the saved trace after the backend returns. The frontend formats results and the backend computes them.

## 9. Follow a historical Microsoft report

| File and function | Input, operation, output and next step |
| --- | --- |
| `frontend/app/reports/page.tsx`, `generate` | Selected Microsoft run ID. Sends an English POST using `lib/api.ts`. |
| `backend/app/api/reports.py`, `generate` | Run UUID and language. Reads the saved `agent_runs` row and hands it to LangGraph. |
| `backend/app/agents/workflow.py`, `synthesize` | Saved run and context. The historical branch uses the evidence period and stored FinBERT scores. A new agent run would inspect evidence first and may score missing text. |
| `backend/app/agents/synthesis_nodes.py`, `generate_synthesis` | Evidence, language and model settings. Checks the model identity and tries the validated cache before requesting Ollama. |
| `backend/app/services/synthesis.py`, `validate_synthesis` | Qwen3 draft and allowed references. Checks the draft and returns structured text or an error for the bounded repair. |
| `backend/app/agents/synthesis_nodes.py`, `finalize_report` | Validation and evidence results. Attaches verified statistics and evidence URLs and calls `report_repository.save_report`. |
| `backend/app/api/reports.py`, `retrieve` | Report UUID. Returns persisted JSON for the frontend `ReportView`. |

## 10. Testing and scientific limits

Unit tests exercise metrics, filtering, and validation. Integration tests run FastAPI and SQLite with controlled HTTP and model responses. Real inference uses installed FinBERT weights and the local Qwen3 server. Browser tests check that API records reach the dashboard. Phase 7 used 200 human-labeled SEntFiN headlines, five routing scenarios, five real Qwen3 report requests and a completed AI-assisted human review of 15 generated claim entries. [Phase 7 results](../evaluation/RESULTS.md)

- **Accuracy** is the proportion of all predictions that match the reference labels. **Precision** for a class is the fraction of predictions of that class that are correct. **Recall** is the fraction of reference examples of that class found by the classifier.
- **F1** is the harmonic mean of precision and recall. Macro F1 averages the three class F1 values equally. A **confusion matrix** shows reference labels by row and predictions by column. Diagonal cells are correct and off-diagonal cells show the kinds of errors.
- **Training-data leakage** can inflate a performance estimate when evaluation examples appeared in training or influenced model selection. FinBERT was fine-tuned on Financial PhraseBank, so Phase 7 used SEntFiN and screened for normalized exact PhraseBank overlap. The screen leaves broader training exposure uncertain.
- **Evidence grounding** supplies the model with selected records and limitations. **Citation validity** checks that each ID maps to a supplied record. **Citation support** asks whether the cited evidence substantiates the claim. In the assisted review, an accepted claim correctly described a price below its peak but lacked evidence for its comparison with the broader market. That claim was only partially supported.
- **Validation and repair** check completion, JSON, citations and detectable prose violations. A rejected draft can trigger one new request with the validation error. The application records the final status and preserves valid evidence.
- **Prediction caching** validates the model revision, scored text and token limit. **Report caching** checks the saved run and generation input identity, including model digest and prompt. Cache hits avoid the corresponding inference while retaining traceability.

## 11. Modify or debug the project

Historical mode imports a fixed dataset subset and uses a past reference date. Imported evidence remains distinct from live sources. A missing prediction is scored locally, and a valid stored prediction is reused. An insufficient historical sample terminates with its evidence warning and does not expand the selected period. [Phase 7.3 demonstration](rapport/PHASE_7_3_HISTORICAL_ANALYSIS.md)

- Add companies in `backend/app/companies.py` or through `MARKETPULSE_COMPANIES`. Adjust collection variables in `.env.example` and review the alias and relevance tests.
- Change eligibility in `services/preprocessing.py` and `sentiment_repository.py`. Check `MARKETPULSE_FINBERT_BATCH_SIZE`, `MARKETPULSE_FINBERT_MAX_TOKENS`, and the pinned model revision before comparing scores.
- Change local generation settings in `.env.example` and edit `SYSTEM_PROMPT` or `REPORT_FORMAT` in `services/synthesis.py`. Exercise prompt changes with the focused report tests and one real report on a database copy.
- Add nodes or change transitions in `agents/workflow.py`. Run agent tests and regenerate `docs/agent-workflow.md` with `backend.export_agent_graph`.
- Update the overview chart in `frontend/app/page.tsx` or share a component through `frontend/components`. Run TypeScript, lint, tests and a browser check.
- Run `.\.venv\Scripts\python.exe -m pytest backend/tests/test_reports.py -q`. For backend failures, inspect the HTTP status and trace, then check Ollama `/api/tags`. For frontend API failures, verify `NEXT_PUBLIC_API_URL`, `/health`, and the browser origin against FastAPI CORS settings.

## 12. Understand the Phase 6.1 interface

- `components/providers.tsx` uses `next-themes` to apply a light or dark class to the document before painting. Selecting System delegates that class to the operating-system preference. `app/globals.css` maps the class to semantic theme variables for panels, controls, chart fills and evidence warnings.
- `components/motion.tsx` contains a short entry reveal and a numerical transition. Motion's reduced-motion setting and CSS media query remove most movement. The report's verified figures and accessible chart description retain their exact values independently of the animation.
- `components/loading.tsx` represents actual pending `useApi` reads or explicit POST requests. It uses silhouettes of the table, metrics, timeline and report rather than invented data. The timer has no information about internal inference progress, so it reports elapsed time only.
- `app/architecture/page.tsx` observes chapter sections with `IntersectionObserver`. It uses the current section index to highlight an SVG node and animate its connecting path. Buttons change the fragment and scroll to that chapter. Animated packets are an illustration of the educational sequence. The recorded cached path comes from `run.trace` and the possible automatic path is documented separately.
- `components/trace.tsx` displays completed node durations, decisions, reasons, and warnings. Expanding a node shows its recorded timestamps and counts. The UI never streams step states during an ordinary synchronous request.
- To revise the tour, edit the chapter text in `lib/architecture.ts` and its evidence example in `app/architecture/page.tsx`. Keep chapter IDs stable for links and compare conditional paths with `backend/app/agents/workflow.py` and the compiled graph.
