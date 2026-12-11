# MarketPulse AI academic presentation

[V2 storytelling PowerPoint](MarketPulse_AI_Presentation_V2_Storytelling.pptx) · [V2 generator](generate_storytelling_presentation.js) · [V2 speaking outline](presentation_storytelling_outline.md)

V2 uses 24 main topics across 30 physical main slides. Four topics use successive slides with fixed object positions so that a press of **Next** reveals the next part. The 30-minute plan includes four minutes for the interface and demonstration. Eight appendix slides support questions outside that timing.

[V1 technical PowerPoint](MarketPulse_AI_Presentation_V1_Technical.pptx) · [Archived V1 generator](generate_technical_presentation.js) · [V1 speaking outline](presentation_outline.md)

The V1 deck and its generator were archived byte for byte. The archived generator still uses its original output filename if run independently.

## Regenerate the presentation

Run from the project root in PowerShell. Use Node.js 20 or later with npm. Generation was verified with Node.js 26.13.1 and PptxGenJS 4.0.1. The build directory is ignored by Git and the installation leaves the application dependencies alone.

```powershell
npm.cmd install --prefix data/phase8-1-presentation --save-exact --no-audit --no-fund pptxgenjs@4.0.1
node docs/presentation/generate_storytelling_presentation.js
```

The V2 generator writes the storytelling PowerPoint and outline here. Edit the source to regenerate both, or open the PowerPoint to edit native text, tables and diagrams. In PowerPoint, select **View → Notes** to inspect notes and use **Presenter View** during delivery. Timings on the physical builds sum to the topic time shown in the outline. Each build advances on a click. Selected slides use standard short PowerPoint fade transitions, added to the slide XML after generation. The diagram reveals use successive slides, with no object animation or Morph dependency. Existing PNG charts and screenshots remain embedded images.

The project logo comes from `frontend/public/brand/`. V2 uses the supplied FSBM logo from `docs/academic/assets/`. The screenshot and compiled graph paths are documented in the [academic figure index](../rapport/INDEX_CAPTURES.md). The generator reads four exported Phase 7 PNGs from `data/phase7-evaluation/figures/`. On a fresh clone, copy these existing, aggregate-only figures from the evaluation workspace. If you have the corresponding saved metrics and completed annotation results, recreate the figures without inference using the [Phase 7 figure commands](../../evaluation/README.md). Both PPTX files include their assets and open without the dataset, model files or Node.js.

## Verified model settings

| Setting | Recorded value and ownership | Purpose and limitation |
| --- | --- | --- |
| FinBERT weights and revision | `ProsusAI/finbert`, `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031` in `backend/app/config.py` | Pins the evaluated weights and tokenizer. Local safetensors and the matching revision must be provisioned. |
| FinBERT architecture | Pinned snapshot config declares BERT sequence classification, 12 layers, hidden size 768, 12 heads, FFN size 3,072 and 512 positions. Phase 3 measured 109,484,547 parameters. | These values come from the pretrained model. The project performed inference with the supplied three-class head. |
| FinBERT batch and tokens | Application defaults of 8 and 128 in `config.py`. `services/finbert.py` applies padding, truncation and the attention mask from the tokenizer. | Batching and truncation keep CPU work bounded. Truncation can remove context. |
| FinBERT runtime | `services/finbert.py` uses CPU, `eval()` and `torch.inference_mode()`. | Evaluates the fixed model with training behavior and gradients disabled. |
| Qwen3 weights | Phase 7 recorded `qwen3:4b-instruct`, 4.0B, GGUF Q4_K_M, 2,497,293,803 bytes, digest `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`. | Compact quantized weights fit the local deployment budget. Disk size differs from resident memory. |
| Qwen3 sampling | Temperature 0.2 is an application setting passed by `services/ollama.py`. Other sampling settings such as `top_p` and `top_k` are unspecified by the application. | Temperature limits sampling variability. The project did not tune sampling systematically. |
| Qwen3 context and output | `num_ctx=4096` and `num_predict=512` are explicit application settings. The client also sends `think=false`, `stream=false` and a JSON output schema. | These values bound prompt and generation resources. Long inputs can limit usable evidence or truncate output. |
| Generation and repair | One generation slot and 120-second timeout by default in `config.py`. One repair is allowed by `agents/synthesis_nodes.py`. | Bounds local resource use and repeat attempts. A repaired draft can still fail. |
| Measured environment | Ollama 0.40.21 and Intel Core i5-11400H, 15.84 GiB usable RAM, RTX 3050 Ti Laptop with 4,096 MiB VRAM. The accepted Phase 7 report generated at 19.15 tokens/s. Post-run Ollama recorded 2.34 GB in VRAM of 3.53 GB allocated. | These are observations on one laptop. FinBERT used a CPU-only PyTorch build. |

## Historical NVIDIA demonstration

Use the saved Phase 7.3 verification database, which contains 31 scored NVIDIA headlines and the validated report. To protect the verification database, start from a fresh destination using the backup command below. The cached execution and saved report viewing require no new generation.

```powershell
# Terminal 1, from the repository root
New-Item -ItemType Directory -Force data/phase8-1-presentation | Out-Null
.\.venv\Scripts\python.exe -m backend.verify_finbert copy-database data/phase7-3-verification/historical.sqlite3 data/phase8-1-presentation/defense.sqlite3
$env:MARKETPULSE_DATABASE_PATH = (Resolve-Path 'data/phase8-1-presentation/defense.sqlite3').Path
$env:HF_HUB_OFFLINE = '1'
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2, from the repository root
Set-Location frontend
$env:NEXT_TELEMETRY_DISABLED = '1'
$env:NEXT_PUBLIC_API_URL = 'http://127.0.0.1:8000'
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

Open [the NVIDIA dashboard](http://localhost:3000/?ticker=NVDA). Choose **Historical**, **December 6, 2026 UTC**, and **30 days**. In Market News, inspect a dated headline and its original URL. In AI Agent set **Maximum documents** to **50** and keep synthesis off. The request is cached-only. Show the trace and 31 reused predictions. Open Intelligence Reports in the same Historical scope and select report `d0d609da-09b3-4e47-b74c-cdd38641cbf6`. Inspect a citation in the saved report.

The saved database is local and is absent from a public clone. To reproduce dataset preparation, use the following commands from the project root. They acquire only four pinned archives and check the import content. The [Phase 7.3 reproduction guide](../rapport/PHASE_7_3_HISTORICAL_ANALYSIS.md#reproduction-and-defense-walkthrough) explains how to import into a fresh local database. Importing the CSV does not recreate the saved report. Use the saved verification database or the slide 20–21 screenshot fallback if it is unavailable.

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_historical_news
.\.venv\Scripts\python.exe -m scripts.import_historical_news --file data/historical/financial_news.csv --dry-run
```

## Data and distribution

Keep the downloaded archives, imported records and saved database local for academic use. The presentation's two historical screenshots show aggregate results and the execution trace. Review publisher permissions before adding article excerpts or screenshots that expose those excerpts. [Webz.io usage terms](https://github.com/Webhose/free-news-datasets/blob/master/tou.MD)
