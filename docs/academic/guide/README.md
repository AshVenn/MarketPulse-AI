# Understanding MarketPulse AI

The 30-page study guide builds independently of the report and presentation. The LaTeX entry point is `main.tex`. Each chapter selects short excerpts from this checkout, with their original relative paths and line numbers. The build collects them in `data/phase8-2/guide/listings/` so LaTeX starts each listing at the declared source line.

## Rebuild on Windows

From the repository root using the existing portable Tectonic installation:

```powershell
.\.venv\Scripts\python.exe docs/academic/guide/build.py --compiler .\data\phase8-2\tex\tectonic.exe --cached
```

If Tectonic is already on PATH, omit `--compiler` and its value. Omit `--cached` on the first run to let Tectonic retrieve standard LaTeX resources. The script runs with the Python standard library, writes build files under `data/phase8-2/guide/`, and copies the compiled PDF into this directory. The guide uses the existing shared LaTeX style and logos. Its two PNG charts are copies of the recorded Phase 7 figures, included locally so the guide can compile without the ignored evaluation directory.

## Evidence used in the examples

| Guide excerpts | Source and treatment |
| --- | --- |
| GDELT and SEC EDGAR | `gdelt-batches.json` and `responses.json` in `data/phase2-1-verification/20261203T153916179564Z/`. The raw live SEC response was unavailable, so the guide labels the upstream array example as the existing test fixture and shows the real normalized filing separately. |
| Historical evidence and predictions | One pinned Webz.io archive entry, its prepared CSV row, its imported document and its stored NVIDIA prediction. The CSV row is formatted as JSON for comparison. Publisher text and selected URLs are redacted. FinBERT logits were not archived. |
| Model input and settings | Two illustrative headlines encoded with the pinned local tokenizer. The logits and the worked aggregate use separate illustrative probability calculations. The Ollama options excerpt fits saved settings into the current request keys. The raw HTTP wrapper was not saved. |
| Workflow, prompt, report and API traces | `data/phase7-evaluation/results/synthesis_raw_outputs.json` holds the Microsoft prompt, rejected draft and settings. `data/phase7-3-verification/demonstration.json` holds the NVIDIA request, scoring and reuse traces, aggregate, validation error, accepted synthesis and API result. These are selected fields from separate runs where indicated. |
| Evaluation figures | Existing Phase 7 FinBERT confusion matrix and Qwen3 validation outcomes. The guide also summarizes the completed AI-assisted human claim review and the separate historical demo. |

The guide uses saved experimental results. Preparing it did not require model inference, new financial collection, training, or historical database changes.
