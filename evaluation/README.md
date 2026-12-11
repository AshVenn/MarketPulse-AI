# Reproduce the Phase 7 evaluation

From the repository root, use the Windows Python 3.11 virtual environment. Keep the Phase 6 verification database at `data/phase6-verification/dashboard.sqlite3` and the pinned FinBERT safetensors in the local Hugging Face cache. The report experiments need the installed `qwen3:4b-instruct` model and the local Ollama server. Start Ollama following the project setup. The evaluation never pulls model weights. [Project setup](../README.md#synthesize-historical-evidence-with-ollama)

Install the two evaluation-only dependencies if needed. Run generation before the cache benchmark so it can reuse the recorded attempts. Time the operations when other inference processes are idle.

```powershell
.\.venv\Scripts\python.exe -m pip install -r evaluation/requirements.txt
$env:HF_HUB_OFFLINE = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:LANGSMITH_TRACING = 'false'
$env:OLLAMA_NO_CLOUD = '1'
.\.venv\Scripts\python.exe -m evaluation.evaluate_finbert
.\.venv\Scripts\python.exe -m evaluation.evaluate_agent
.\.venv\Scripts\python.exe -m evaluation.evaluate_synthesis
.\.venv\Scripts\python.exe -m evaluation.benchmark_cache
.\.venv\Scripts\python.exe -m evaluation.generate_figures
.\.venv\Scripts\python.exe -m evaluation.verify_evidence
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe -m pip check
```

The first FinBERT run downloads the pinned SEntFiN CSV and attempts to acquire the PhraseBank reference over HTTPS. You can download and validate the input files first with `.\.venv\Scripts\python.exe -m evaluation.evaluate_finbert --download-only`. Both datasets stay local. SEntFiN's repository carries the MIT license. The PhraseBank distribution is CC BY-NC-SA 3.0 and is used here only for non-commercial overlap screening. Retain attribution and consider underlying headline rights before redistribution. [Pinned SEntFiN dataset and license](https://github.com/pyRis/SEntFiN/tree/eba43610fe3cb57a3e5773cd6c037da1f8992ad5) · [PhraseBank dataset card](https://huggingface.co/datasets/takala/financial_phrasebank)

The first database-dependent command creates `evaluation.sqlite3` by backing up the read-only Phase 6 source. Agent scenarios and FinBERT timings use disposable copies for prediction removal. Each synthesis experiment batch adds five reports to the evaluation database and replaces the previous run's raw files. Archive `data/phase7-evaluation/` before rerunning if you need the earlier outputs. Timings measure in-process requests through the production FastAPI routes, including real loopback HTTP for Ollama.

| Under `data/phase7-evaluation/` | Contents |
| --- | --- |
| `datasets/` | Downloaded files and checksums, `finbert_test_sample.csv` |
| `results/` | FinBERT predictions and metrics, agent scenarios and traces, synthesis drafts and outcomes, claim worksheet, cache measurements, integrity record |
| `figures/` | Confusion matrix, validation outcomes, cache comparison and factual-grounding results as 300 dpi PNGs |

## Complete the human review

The recorded Phase 7 worksheet is complete. The AI-assisted human review covers 15 claim entries citing three unique headlines. The final review status and counts are in `results/claim_annotation_metrics.json`. The generation metrics remain the original experiment record. [Factual-grounding results](RESULTS.md#claim-level-factual-grounding)

Open `data/phase7-evaluation/results/claim_annotation.csv` as UTF-8. The worksheet selects claims round-robin across experiments, preserving production section and claim order. It uses each accepted report or the latest parseable rejected draft. The current worksheet has three accepted-report claims and twelve rejected-draft claims.

Read the cited headlines and open the source URLs when available. Check the direction, entity, strength and causal wording of the claim against the evidence. Use the supplied backend statistics for quantitative statements about this sample. Enter one judgment per row and write the evidence rationale in `annotation_comments`.

| Value for `human_judgment` | Decision rule |
| --- | --- |
| Supported | The evidence substantiates the full claim. |
| Partially supported | The evidence substantiates only part of the claim or a weaker version. |
| Unsupported | The available evidence provides no adequate basis for the claim. |
| Contradicted | The available evidence directly conflicts with the claim. |
| Not assessable | Essential evidence cannot be evaluated, for example when a source is unavailable. |

Save the CSV with its original column headers. The following command writes `results/claim_annotation_metrics.json`, including rates among reviewed rows, coverage and breakdowns by output origin. Blank judgments remain pending. Supply `--worksheet <path>` to summarize another copy.

```powershell
.\.venv\Scripts\python.exe -m evaluation.evaluate_synthesis --annotations
```

To rebuild the blank worksheet from existing raw outputs without calling Ollama, use `--prepare-worksheet`. The script protects the default worksheet once it contains judgments.

Render the factual-grounding figure from the completed annotation metrics without rerunning inference or replacing the earlier figures.

```powershell
.\.venv\Scripts\python.exe -m evaluation.generate_figures --factual-grounding-only
```
