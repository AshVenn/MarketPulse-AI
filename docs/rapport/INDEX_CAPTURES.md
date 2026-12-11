# Academic screenshot index

Commands start at the repository root in PowerShell. Historical screenshots retain their original files and content. Use the English captions below in the final report.

| Phase | Existing file | English academic caption |
| --- | --- | --- |
| 1 | `01_structure_projet.png` | Phase 1 workspace and separation of backend components. |
| 1 | `02_api_swagger.png` | Historical FastAPI interface showing the initial health and news endpoints. |
| Current | `02b_api_swagger_current.png` | Current FastAPI documentation showing all 13 routes across health, collection, sentiment, agent execution, and reports. |
| 2 | `03_collecte_multisources.png` | Collection of financial evidence and source-level results. |
| 2 | `04_tests_backend.png` | Automated backend tests for data collection and API behavior. |
| 3 | `05_configuration_finbert.png` | Configuration of the pretrained FinBERT model. |
| 3 | `06_classification_finbert.png` | FinBERT classifications on three synthetic financial statements. |
| 3 | `07_agregation_sentiment.png` | Analysis and aggregation of sentiment in collected financial headlines. |
| 4 | `08_graphe_langgraph.png` | Historical Phase 4 LangGraph workflow for evidence collection and sentiment analysis. |
| Current | `08b_graphe_langgraph_current.png` | Final MarketPulse AI workflow compiled with LangGraph. |
| 4 | `09_execution_agent.png` | Recorded agent workflow and routing decisions based on available evidence. |
| 5 | `10_inference_locale_qwen3.png` | Local Qwen3 inference through Ollama and measured generation performance. |
| 5 | `11_synthese_financiere.png` | Historical French financial synthesis grounded in FinBERT results and collected sources. |

## Current API reference

The [current Swagger screenshot](captures/01_environnement/02b_api_swagger_current.png) is the API reference for the final application. The original Phase 1 screenshot remains in the same folder. Start FastAPI using the [startup commands](../../README.md#run-the-english-dashboard), open `http://127.0.0.1:8000/docs` at 1440 pixels wide, collapse **Schemas**, and capture the full endpoint list. The capture used the live `/openapi.json` response with Swagger UI 5.36.0 served from a temporary local copy because the capture browser could not load the CDN bundle.

## Phase 3 · FinBERT evidence

Files 05–07 are in `docs/rapport/captures/03_analyse_sentiment/`. The first command prints model identity, revision, architecture, parameter count, labels and CPU device. The second prints the synthetic statements, probabilities, predicted labels, confidence and score.

```powershell
.\.venv\Scripts\python.exe -m backend.verify_finbert model
.\.venv\Scripts\python.exe -m backend.verify_finbert synthetic
```

For the historical aggregation, prepare a copy of the Phase 2.1 database, then start FastAPI in the first terminal.

```powershell
$sourceDb = 'data/phase2-1-verification/20261203T153916179564Z/live.sqlite3'
$sentimentDb = 'data/phase3-verification/finbert.sqlite3'
if (!(Test-Path $sentimentDb)) {
    .\.venv\Scripts\python.exe -m backend.verify_finbert copy-database $sourceDb $sentimentDb
}
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path $sentimentDb).Path
$env:HF_HUB_OFFLINE = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, show the aggregate counts, mean, coverage and warning.

```powershell
$base = 'http://127.0.0.1:8000'
$s = (Invoke-RestMethod -Method Post "$base/api/analyze/MSFT").summary
[pscustomobject]@{
    Company = $s.ticker
    Documents = $s.total_documents
    Eligible = $s.eligible_documents
    Analyzed = $s.scored_documents
    Positive = $s.label_counts.positive
    Negative = $s.label_counts.negative
    Neutral = $s.label_counts.neutral
    MeanSentiment = '{0:F6}' -f $s.mean_sentiment
    Coverage = '{0:P0}' -f $s.coverage
    Warning = $s.insufficient_sample_warning
} | Format-List
```

## Final architecture · Compiled LangGraph workflow

Use [capture 08b](captures/04_orchestration_agentique/08b_graphe_langgraph_current.png) in the final report's architecture section. The graph shows how the agent collects or reuses data, scores and prepares evidence, and optionally persists that evidence before local Qwen3 synthesis. Report generation can also start from a saved run. Python checks the draft's structure and citation IDs, allows one repair if validation fails, and finalizes the report status.

Phase 7.3 uses the same compiled graph. Historical mode sets a fixed publication window and forces cached-only routing, so it takes the stored-evidence path from inspection. Capture 15 shows how live sources and historical imports feed that pipeline.

To reproduce the diagram, export the compiled workflow and open the Markdown preview with `Ctrl+Shift+V` in VS Code. The report figure uses the bundled Mermaid renderer on a white background. [Compiled Mermaid source](../agent-workflow.md)

```powershell
.\.venv\Scripts\python.exe -m backend.export_agent_graph
code docs/agent-workflow.md
```

## Phase 4 · Historical agent workflow

[Capture 08](captures/04_orchestration_agentique/08_graphe_langgraph.png) records the initial compiled graph. Capture 09 in the same folder records an actual cached run from that phase.

Start FastAPI with the Phase 4 backup. Read the original historical run to retain its exact 45-day window. Running the workflow today would calculate a new period.

```powershell
$agentDb = 'data/phase4-verification/agent.sqlite3'
if (!(Test-Path $agentDb)) {
    .\.venv\Scripts\python.exe -m backend.verify_finbert copy-database 'data/phase3-verification/finbert.sqlite3' $agentDb
}
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path $agentDb).Path
$env:HF_HUB_OFFLINE = '1'
$env:LANGSMITH_TRACING = 'false'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

```powershell
$base = 'http://127.0.0.1:8000'
$r = Invoke-RestMethod "$base/api/agent/runs/2386bfba-dab9-4b14-8fda-e876f1aa71ad"
$q = $r.evidence_quality
"$($r.ticker) | Status: $($r.status) | Collection rounds: $($r.collection_rounds.Count)"
"Available: $($q.available_documents) | Eligible: $($q.eligible_documents) | Analyzed: $($q.scored_documents) / $($q.minimum_sample) | Publishers: $($q.scored_publishers)"
"Coverage: $('{0:P0}' -f $q.eligible_document_coverage) | Citations: $($r.evidence.documents.Count)"
$r.trace | Format-Table node, decision, reason -Wrap -AutoSize
$r.warnings | ForEach-Object { "Warning: $_" }
```

## Phase 5 · Historical French synthesis

Files 10 and 11 are in `docs/rapport/captures/05_synthese_llm/`. File 10 records preliminary local inference and file 11 records the original French report. Start Ollama and FastAPI following the README, using `data/phase5-verification/synthesis.sqlite3` for the historical terminal view. The formatter now uses English labels and preserves the recorded French analysis verbatim.

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe -m backend.verify_synthesis --report-id b08dab40-76ce-40a8-ae32-3aad7e4590e8
```

## Current branded dashboard and architecture tour

Use `data/phase6-verification/dashboard.sqlite3`, FastAPI on `127.0.0.1:8000`, and Next.js on `localhost:3000`. Follow the [startup commands](../../README.md#run-the-english-dashboard). Use the stored Microsoft run `2386bfba-dab9-4b14-8fda-e876f1aa71ad` and English report `67b34978-f110-4122-8e2f-c223506c9306`. For a fresh Phase 6 backup, generate the English report through the saved run and substitute the newly returned report ID. Use the validated report and keep the saved evidence period visible.

The four images show the Phase 7.3 dashboard in **Light** at 100% zoom. Keep **Live** selected when viewing the saved Microsoft evidence. The captures are in `docs/rapport/captures/06_interface_utilisateur/`. The original green Phase 6.1 screenshots are preserved in [the Phase 6.1 archive](captures/06_interface_utilisateur/archive-phase-6-1/). The Phase 1–5 captures still illustrate their original project stages and experiments.

| File and exact browser URL | Required view | English academic caption |
| --- | --- | --- |
| `12_market_overview.png` · [Microsoft overview](http://localhost:3000/?ticker=MSFT) | 1440 × 1000. At the top, include the saved period, insufficient-evidence warning, score, document counts, donut and evidence quality. | MarketPulse AI overview displaying financial sentiment indicators, sentiment distribution and evidence quality. |
| `13_agent_execution.png` · [Saved Microsoft run](http://localhost:3000/agent?ticker=MSFT&run=2386bfba-dab9-4b14-8fda-e876f1aa71ad) | 1440 × 1170. Keep the selected saved run. Include the evidence period, status, coverage, warnings and four recorded decision nodes. | Interactive agent execution interface displaying recorded LangGraph nodes, conditional routing decisions and evidence limitations. |
| `14_financial_report.png` · [English Microsoft report](http://localhost:3000/reports?ticker=MSFT&report=67b34978-f110-4122-8e2f-c223506c9306&run=2386bfba-dab9-4b14-8fda-e876f1aa71ad) | 1440 × 1530. Scroll to the report header and open Generation and validation details. Include verified indicators, English findings, sources and limitations. Keep report history and generation controls outside the crop. | Qwen3-generated financial intelligence report displaying verified sentiment indicators, evidence citations and analytical limitations. |
| `15_architecture_storytelling.png` · [Financial data sources chapter](http://localhost:3000/architecture#sources) | 1440 × 700. Wait for Sources to highlight and capture the system map and both ingestion paths. | Architecture tour showing live GDELT and SEC EDGAR evidence and imported historical headlines entering the same normalization and SQLite pipeline. |

## Phase 7 · Scientific figures

From the repository root, regenerate the three original figures from saved experiment metrics with `.\.venv\Scripts\python.exe -m evaluation.generate_figures`. Reproduce the factual-grounding figure from the completed annotation metrics with `.\.venv\Scripts\python.exe -m evaluation.generate_figures --factual-grounding-only`. [Inputs and commands](../../evaluation/README.md) · [Results and limitations](../../evaluation/RESULTS.md)

| Experiment and file path | English academic caption | Scope |
| --- | --- | --- |
| A · `data/phase7-evaluation/figures/finbert_confusion_matrix.png` | Confusion matrix of FinBERT financial sentiment classification on the selected single-entity SEntFiN evaluation sample. | 200 stratified external headlines. Entity-level reference and headline-level prediction can differ. |
| C · `data/phase7-evaluation/figures/qwen3_validation_outcomes.png` | Observed validation outcomes of local Qwen3 financial synthesis under the existing evidence-grounded generation and bounded repair configuration. | Five runs on the same frozen evidence. The counts describe structural validation. |
| C · `data/phase7-evaluation/figures/qwen3_factual_grounding.png` | AI-assisted human factual-grounding judgments for 15 Qwen3 claim entries citing three unique headlines. | Includes accepted and rejected outputs and repeated claims. Percentages describe the reviewed entries. |
| D · `data/phase7-evaluation/figures/cache_performance_comparison.png` | Measured execution latency for new AI computation and cached-result reuse under controlled local evaluation conditions. | Three FinBERT comparisons and three report cache hits. The Qwen3 new-generation panel uses one accepted report and excludes four failed runs. |

## Phase 7.1 · Source feasibility evidence

The access review ended before live X collection. The evidence for this phase is the written access decision, upstream fixture checks and cached-source baseline. [Phase 7.1 feasibility record](PHASE_7_1_SOURCE_FEASIBILITY.md)

## Phase 7.3 · Historical analysis

Use a 1440 × 1050 desktop viewport in Light mode. Set `?ticker=NVDA`, choose **Historical**, enter December 6, 2026 and set the lookback to 30 days. Capture the overview after data loads. On AI Agent, set the maximum to 50 and run with synthesis off to reproduce the recorded cache reuse. [Setup and actual results](PHASE_7_3_HISTORICAL_ANALYSIS.md)

| File | Academic caption |
| --- | --- |
| [historical_market_analysis.png](captures/08_historical_analysis/historical_market_analysis.png) | Historical NVIDIA overview for November 7–December 6, 2026 UTC, showing 31 eligible and scored Webz.io headlines. |
| [historical_agent_execution.png](captures/08_historical_analysis/historical_agent_execution.png) | Historical LangGraph execution reusing 31 NVIDIA predictions with zero new scores and no external financial collection. |
