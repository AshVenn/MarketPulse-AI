# MarketPulse AI academic documents

- [Final academic report](report/MarketPulse_AI_Academic_Report.pdf) and [LaTeX entry point](report/main.tex)
- [Academic understanding guide](guide/MarketPulse_AI_Understanding_Guide.pdf) and [LaTeX entry point](guide/main.tex)

Both documents use the shared style in [shared/style.tex](shared/style.tex). The academic report includes the BibTeX database in [report/references.bib](report/references.bib). The guide uses worked examples, a code-reading roadmap and defense questions. The supplied faculty logo is in [assets](assets/) and the application icon comes from the existing frontend brand assets.

## Build in PowerShell

From the repository root, use Tectonic 0.15.0 or a compatible installation. The optional portable Windows executable path below matches the verification environment. On the first run, omit the cached switch to let Tectonic fetch standard LaTeX packages and Latin Modern fonts. Thereafter the cached command can run offline.

    .\.venv\Scripts\python.exe docs/academic/build.py --compiler .\data\phase8-2\tex\tectonic.exe
    .\.venv\Scripts\python.exe docs/academic/build.py --compiler .\data\phase8-2\tex\tectonic.exe --cached

If Tectonic is on PATH, run the following.

    .\.venv\Scripts\python.exe docs/academic/build.py

The script writes build logs to the ignored directories data/phase8-2/report and data/phase8-2/guide and copies the finished PDFs next to their sources. It runs only LaTeX and BibTeX. The PDFs open without the compiler, local database or application.

## Existing evidence inputs

The dashboard captures and compiled LangGraph figure are under [docs/rapport/captures](../rapport/captures/), with captions and origins in the [academic capture index](../rapport/INDEX_CAPTURES.md). The report also reads four saved, aggregate Phase 7 figures from data/phase7-evaluation/figures:

- finbert_confusion_matrix.png
- qwen3_validation_outcomes.png
- qwen3_factual_grounding.png
- cache_performance_comparison.png

The figure directory is ignored by Git. On a fresh clone, copy those existing PNGs from the local verification workspace into that directory. If the corresponding saved metrics and annotations are available, they can also be recreated with the [Phase 7 figure commands](../../evaluation/README.md), without new inference. No restricted datasets or model weights are needed to compile either document. The historical NVIDIA instructions require the local verification database only when reproducing the application demonstration. The database, archives and imported publisher records remain local.
