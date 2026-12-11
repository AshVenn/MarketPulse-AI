# Experimental results

## Phase 3 · Local FinBERT

The experiments ran on the Intel Core i5-11400H CPU with 15.84 GiB of usable RAM and PyTorch `2.15.0+cpu`. `ProsusAI/finbert` revision `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031` has 109,484,547 parameters and uses a 12-layer `BertForSequenceClassification` architecture. `id2label` orders the outputs as positive, negative, and neutral. The tests used cached safetensors and `HF_HUB_OFFLINE=1`. [FinBERT model and CC BY-NC-SA 4.0 weight license](https://huggingface.co/ProsusAI/finbert)

Confidence is the maximum of the three softmax probabilities. The score is `P(positive) − P(negative)`. The most probable class determines the label, so a neutral label can have a nonzero score.

| Synthetic financial statement | P(positive) | P(negative) | P(neutral) | Prediction | Confidence | Score |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Microsoft reported stronger than expected quarterly earnings. | 0.943542 | 0.037158 | 0.019299 | Positive | 0.943542 | +0.906384 |
| The company announced a significant decline in revenue and operating profit. | 0.007653 | 0.974591 | 0.017756 | Negative | 0.974591 | −0.966937 |
| The company will publish its quarterly financial report on Friday. | 0.018046 | 0.042936 | 0.919018 | Neutral | 0.919018 | −0.044890 |

These examples exercise the inference pipeline. Scientific performance requires annotated data and a separate evaluation protocol.

### Collected headlines

The Phase 2.1 database copy contained 23 articles and 24 source observations. The four companies without eligible headlines have null means and coverage. The five eligible headlines concern Microsoft.

| Company | Collected | Eligible | Analyzed | Context only | Positive / negative / neutral | Mean | Mean confidence | Coverage |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| AAPL | 3 | 0 | 0 | 3 | 0 / 0 / 0 | `null` | `null` | `null` |
| NVDA | 7 | 0 | 0 | 7 | 0 / 0 / 0 | `null` | `null` | `null` |
| MSFT | 13 | 5 | 5 | 8 | 0 / 3 / 2 | −0.531804 | 0.926455 | 100% |
| TSLA | 0 | 0 | 0 | 0 | 0 / 0 / 0 | `null` | `null` | `null` |
| AMZN | 0 | 0 | 0 | 0 | 0 / 0 / 0 | `null` | `null` | `null` |

| Microsoft headline subject and source | P(positive) | P(negative) | P(neutral) | Prediction | Confidence | Score |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Microsoft stock down 13% · [The Motley Fool](https://www.fool.com/investing/2026/11/26/tech-stock-sell-off-down-13-is-microsoft-a-buy-now/) | 0.020533 | 0.879434 | 0.100033 | Negative | 0.879434 | −0.858900 |
| Stock price 11% below its high · [Foreign Policy Journal](https://www.foreignpolicyjournal.com/2026/11/24/microsoft-nasdaq-msft-stock-price-sits-11-below-record-highs-despite-mondays-nvidia-driven-tech-rally/) | 0.028531 | 0.959217 | 0.012253 | Negative | 0.959217 | −0.930686 |
| Whether Microsoft is the best big tech stock to buy · [The Motley Fool](https://www.fool.com/investing/2026/11/24/is-microsoft-the-best-big-tech-stock-to-buy-now/) | 0.089986 | 0.014506 | 0.895509 | Neutral | 0.895509 | +0.075480 |
| Anthropic spreadsheet and Microsoft stock · [The Motley Fool](https://www.fool.com/investing/2026/11/11/anthropic-now-makes-its-own-spreadsheet-software-here-s-what-i-d-do-with-microsoft-stock/) | 0.023562 | 0.028053 | 0.948385 | Neutral | 0.948385 | −0.004491 |
| Withdrawal from a Texas data center project · [Foreign Policy Journal](https://www.foreignpolicyjournal.com/2026/11/05/microsoft-nasdaq-msft-compounds-nscales-ipo-troubles-by-walking-away-from-texas-data-center-expansion/) | 0.009311 | 0.949732 | 0.040956 | Negative | 0.949732 | −0.940421 |

The five headlines came through GDELT and yielded 60% negative and 40% neutral predictions. Publisher means were −0.262637 for three Motley Fool headlines and −0.935554 for two Foreign Policy Journal headlines. The API warns below ten analyzed documents. Coverage applies to five eligible headlines. All five publication dates are unknown in storage, so none appear in daily aggregates. GDELT observation time is stored separately. Confidence and publisher diversity do not establish label accuracy.

### HTTP, SQLite, and CPU measurements

All three sentiment routes returned HTTP 200 through local Uvicorn. A repeated request reused five scores and a forced request updated five predictions. SQLite kept 23 articles, 24 observations, and five predictions with distinct hashes. `PRAGMA integrity_check` returned `ok` and `PRAGMA foreign_key_check` returned no rows. The Phase 2.1 input was read only for the backup.

All 41 automated tests, including 36 from earlier phases, passed in 8.38 s. New tests simulated inference for labels, softmax, concurrent loading, batches and persistence. The scores above were measured with the real local model.

| CPU measurement | Observed result |
| --- | ---: |
| Initial load from local cache, including imports | 8.277 s |
| Warm median, ten single-text requests | 35.3 ms |
| Inference throughput, five batches of eight short texts | 74.79 texts/s |
| Process working set after the test | 767.5 MiB |
| Peak process working set | 774.0 MiB |

A fresh Python process measured tokenization, inference and Python result construction. `GetProcessMemoryInfo` measured process memory. Timing depends on hardware, load, and text length. Reproduce with `.\.venv\Scripts\python.exe -m backend.verify_finbert benchmark`.

## Phase 4 · Live cached LangGraph execution

Two HTTP requests ran LangGraph `1.2.25` against the Phase 3 backup `data/phase4-verification/agent.sqlite3`. Each used `cached_only`, 45 days, and at most 25 documents. Both reused the stored Phase 3 evidence without external collection or new FinBERT inference.

| Company | Available | Eligible | Analyzed | Scored publishers | Collection rounds | Citations | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| MSFT | 13 | 5 | 5 | 2 | 0 | 8 | `insufficient_data`, mean −0.531804 |
| TSLA | 0 | 0 | 0 | 0 | 0 | 0 | `insufficient_data`, mean `null` |

Both HTTP 200 responses recorded `inspect_data → aggregate → assess_evidence → prepare_evidence`. Microsoft returned three negative and two neutral predictions across all eligible headlines, five scored citations and three context citations. The dates were all unknown and the sample fell below ten. Tesla had no eligible evidence. The Microsoft run `2386bfba-dab9-4b14-8fda-e876f1aa71ad` was retrieved verbatim. Its document `0364349988e94f9f33777d85a31e67c5469f9c3a1c37ace95ac4306fccb10fd2` was negative with score −0.858900 and confidence 0.879434. [GDELT-indexed Motley Fool headline](https://www.fool.com/investing/2026/11/26/tech-stock-sell-off-down-13-is-microsoft-a-buy-now/)

Both runs persisted, and ticker-filtered history and traces were retrieved. SQLite kept the 23 articles, 24 observations and five unchanged predictions, hashes, and timestamps. Integrity returned `ok` with no foreign-key violations. All 49 tests passed in 11.05 s, including the 41 earlier tests. Controlled tests simulated collection success, partial failure, HTTP 429, follow-up by recency and the two-round budget. Live verification used cached paths.

## Phase 5 · Backend regression and local French synthesis

| Stage | Backend tests | Additional verification |
| --- | ---: | --- |
| Before simplification | 49 in 39.02 s | Clean dependencies, Python 3.11.9 |
| After simplification, before synthesis | 49 in 12.08 s | Identical OpenAPI, six working read routes and a cached Microsoft run |
| After synthesis | 64 in 19.69 s | Clean dependencies and real FinBERT CPU scores of `+0.906384`, `−0.966937`, and `−0.044890` |

Argument and return annotations in existing Python backend files fell from 339 to 64. Automated synthesis tests simulated Ollama. Live experiments used real local Ollama and a read-only SQLite backup of the original evidence.

Ollama `0.40.21` ran `qwen3:4b-instruct`, GGUF `Q4_K_M`, with 4.0 billion parameters and 2,497,293,803 bytes on disk. The installed digest was `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`. With 4,096 active context tokens, `/api/ps` reported 3,534,917,467 loaded bytes including 2,344,636,907 in VRAM, about 66.3%. The local Intel Core i5-11400H had 15.84 GiB usable RAM and a 4 GiB RTX 3050 Ti. [Qwen3 model and license](https://ollama.com/library/qwen3:4b-instruct)

The saved Microsoft period runs from October 19, 2026 at 18:04:43 UTC to December 3, 2026 at 18:04:43 UTC. The aggregate retained 13 documents, five eligible and analyzed, three negative, two neutral, mean −0.531804, confidence 0.926455, 100% eligible coverage, and five unknown publication dates. `insufficient_data` remained since the heuristic threshold was ten. The workflow reused saved evidence without collection, FinBERT inference, or a recalculated evidence period. Tesla report `136a8f14-006a-443b-990e-730ab5cd25c5` had `skipped`, `not_run`, no mean or citations, and no model request.

The first local draft was rejected for numerical prose and its repair produced a URL. Two intermediate reports passed an earlier structural check, but manual review identified English prose and a wrongly spelled-out proportion. A schema with a negated character expression triggered HTTP 500. The final design uses simple bounds, checks language markers and some spelled-out numbers, and rebuilds the citation index from accepted claim references. Repair starts once from the evidence and the validation error.

### Original French report retained as historical evidence

Report `b08dab40-76ce-40a8-ae32-3aad7e4590e8` passed on the first attempt with the final Phase 5 prompt. A read and cache lookup returned it verbatim. Forced regeneration produced validated report `2808cfc0-76b7-4d30-8acf-463bb7924360`.

> ton est défavorable, marqué par une répétition des signaux négatifs sur les actions de Microsoft.

- D1. « Un titre souligne une baisse des actions de Microsoft, en lien avec une question sur sa viabilité d'achat actuel. » The cited headline asks whether to buy the stock, and the model's wording is awkward. [The Motley Fool, via GDELT](https://www.fool.com/investing/2026/11/26/tech-stock-sell-off-down-13-is-microsoft-a-buy-now/?source=iedfolrf0000001)
- D2. « Un article note que le prix de Microsoft reste en dessous de ses records malgré une hausse du marché technologique. » The cited headline supports the comparison. [Foreign Policy Journal, via GDELT](https://www.foreignpolicyjournal.com/2026/11/24/microsoft-nasdaq-msft-stock-price-sits-11-below-record-highs-despite-mondays-nvidia-driven-tech-rally/)
- Model limitation. « Les titres ne couvrent qu'un petit échantillon de publications, avec une portée limitée en termes de diversité et de profondeur. » The driver and risk lists were empty.

Both URLs came from the original evidence. Two IDs without associated findings were removed from the index. Statistics were checked against the saved evidence. Mandatory limitations retained missing publication dates and context-only treatment. This was a spot review of the headlines and their claims. Systematic claim assessment is part of Phase 7.

| Ollama trial | Load | Prompt evaluation | Generation | HTTP request | Prompt / output tokens | Tokens/s | Validation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier cold attempt, rejected | 4.422 s | 713.264 ms | 17.014 s | 22.231 s | 807 / 379 | 22.28 | 0.603 ms |
| Accepted French report, warm | 5.114 ms | 717.142 ms | 10.566 s | 11.450 s | 810 / 232 | 21.96 | 0.564 ms |
| Accepted French regeneration, warm | 5.679 ms | 45.236 ms | 14.606 s | 14.687 s | 810 / 295 | 20.20 | 0.347 ms |

Ollama supplied load and evaluation times. The backend measured HTTP and validation time. Complete workflow times were 11.473 s and 14.703 s for the accepted reports. The prompt cache reused 809 tokens on regeneration and three on the selected report. The cold attempt used an earlier prompt. The standalone preliminary generation at 26.67 tokens/s was a separate experiment. Both databases returned `ok` and zero foreign-key violations. All 23 articles, 24 observations, five predictions and four historical runs were checked row by row.

## Phase 6 · English synthesis and local dashboard

The Phase 6 database is `data/phase6-verification/dashboard.sqlite3`, created with SQLite backup from the read-only Phase 5 database. The historical Microsoft run is `2386bfba-dab9-4b14-8fda-e876f1aa71ad`. The accepted English report is `67b34978-f110-4122-8e2f-c223506c9306`, generated directly with the same local `qwen3:4b-instruct` manifest used in Phase 5. No external collection or new FinBERT inference took place for this report. The French report `b08dab40-76ce-40a8-ae32-3aad7e4590e8` remained retrievable, with its original language and output.

The saved period is October 19–December 3, 2026 UTC. It contains 13 documents, of which five are eligible and analyzed. It has three negative, two neutral, and zero positive labels, mean sentiment −0.531804, mean confidence 0.926455, and 100% coverage of eligible headlines. All five publication dates are unknown. The historical evidence package has eight references. The report kept `insufficient_data` with a threshold of ten. Python reproduced the exact French-record statistics and period. The three report URLs belonged to the historical package. Cache reuse returned the same English report on explicit English requests.

### Recorded English model output

The following is the verbatim `synthesis` payload in prose order, with citation IDs from the saved JSON.

**Executive summary**

> Headlines indicate a negative sentiment toward Microsoft, citing stock performance and strategic decisions. One headline references a potential threat from Anthropic's spreadsheet software, though framed as speculative. A negative sentiment is expressed regarding Microsoft's withdrawal from Texas data center expansion amid Nscale IPO issues. The sentiment of the titles does not reflect overall company performance due to limited scope and unverified context.

**Key findings**

- D1. “A headline labels Microsoft as a potential sell target amid declining stock performance, questioning if it is a buy now.” [The Motley Fool via GDELT](https://www.fool.com/investing/2026/11/26/tech-stock-sell-off-down-13-is-microsoft-a-buy-now/?source=iedfolrf0000001)
- D2. “Microsoft's stock price is reported as below record highs despite a broader tech rally driven by Nvidia.” [Foreign Policy Journal via GDELT](https://www.foreignpolicyjournal.com/2026/11/24/microsoft-nasdaq-msft-stock-price-sits-11-below-record-highs-despite-mondays-nvidia-driven-tech-rally/)

**Sentiment driver**

- D1, D2, D5. “Negative sentiment is driven by stock price performance and strategic decisions, including withdrawal from Texas data center expansion.” [D5, Foreign Policy Journal via GDELT](https://www.foreignpolicyjournal.com/2026/11/05/microsoft-nasdaq-msft-compounds-nscales-ipo-troubles-by-walking-away-from-texas-data-center-expansion/)

**Risk factors:** Empty list.

**Model limitation**

> A narrow headline sample cannot assess overall company performance due to limited scope and unverified context.

**Citation index:** D1, D2, D5.

The first finding overstates the title with “potential sell target,” and the summary's description of a potential competitive threat is an interpretation. The second finding is a close paraphrase of D2. The driver links negatively classified coverage to the cited themes. These observations show the difference between valid citation references and semantic support. The UI displays the backend's mandatory limitations and retains the unedited report text.

### English inference observations

| Trial | Load | Prompt evaluation | Generation | HTTP request | Prompt / output tokens | Tokens/s | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| First English draft, earlier prompt | 5.411 s | 0.613 s | 20.339 s | 26.381 s | 807 / 402 | 19.77 | Rejected for language and numerical prose. One repair also failed numerical checks. |
| First structurally valid English report | 6.159 ms | 0.598 s | 23.395 s | 24.171 s | 631 / 400 | 17.10 | Passed structure and references. Manual review found unsupported peer and growth inferences. |
| Selected English report, installed model warm | 5.805 ms | 52.745 ms | 13.639 s | 13.922 s | 666 / 306 | 22.43 | `generated` and `passed` on the first attempt of this request. |

The selected run reused 665 cached prompt tokens, took 13.938 s through the backend, and spent 0.667 ms on validation. Additional reports recorded rejected citations and numerical prose during prompt iterations. The final English request uses a citation enum based on the supplied evidence. Its result remains nondeterministic under the configured temperature. Tesla report `86a7266c-559a-4c07-8321-db0a2ac948af` used English metadata, returned `skipped` and `not_run`, and made zero inference calls.

### Browser and regression verification

The production build ran in Microsoft Edge through Playwright against real local Next.js and FastAPI servers. The 1,440 × 1,020 desktop checks covered the saved Microsoft overview, the three-class donut, source-filtered Market News, unknown dates, the historical workflow, English report retrieval and cache reuse, citation navigation, and the architecture page. All five routes fit the 390 × 844 mobile viewport without document-level horizontal overflow. The browser created cached Microsoft run `c0ca28d8-fd6b-4596-9320-5d923de89bca` with 100% eligible coverage and zero collection rounds, then exercised the Tesla skip. Restarting the owned test API at an unreachable Ollama endpoint produced the synthesis-unavailable view while retaining the historical mean. Stopping the API produced the verified connection error. No unhandled page errors were observed.

Backend baseline, post-language and final results were respectively 64 in 19.65 s, 65 in 19.63 s, and 65 in 19.51 s. `pip check`, frontend type checking, ESLint, the five-route production build, and three Node tests passed. Both databases returned `ok` and no foreign-key violations. The Phase 6 backup preserved all 23 original articles, 24 observations, five predictions, five run rows, and 11 report rows verbatim, including the French Microsoft report.

A separate development-server browser trial used `data/phase6-verification/browser-synthesis.sqlite3`, a backup of the dashboard database, to test a fresh cached run with optional English synthesis. Run `b00dfb1c-95ef-4bb8-ab1f-ca1e3b80d511` analyzed five stored headlines without collection. The local model returned numerical prose during both generation and its bounded repair, and report `a3d09ef3-bafa-4727-9402-50fb3efbe33d` returned `failed`. The browser retrieved the failed report and retained the underlying analysis. The historical English demonstration report remains the validated result in the primary verification database.

A later submission through the agent form produced cached run `d6ccaf3e-47bb-4636-8a3e-9fcade1eff16` and validated English report `920a34da-4ac3-40d8-a394-c56f03a2150b`. It generated 306 tokens at 20.96 tokens/s with an HTTP duration of 14.763 s. The development page reloaded during the check, so the persisted run was reopened in the final production build. Edge displayed the recorded synthesis, validation and finalization nodes and retrieved the report through its link. All writes from this experiment stayed in the separate browser backup.

## Phase 6.1 · Interface verification

The baseline was the existing English dashboard. Edge rendered all five routes at 390 and 1440 pixels. TypeScript, lint, three frontend tests and the production build passed. The backend baseline was 65 tests in 22.59 s. The redesigned frontend used the same API and historical evidence, with browser writes isolated to a SQLite backup. The final backend returned 65 tests in 22.83 s and `pip check` remained clean. Final frontend type checking, lint, all three Node tests and the production build passed.

The final Edge production check rendered 50 combinations covering five routes, Light and Dark, and viewport widths of 390, 768, 1280, 1440 and 1920 pixels. It found no document-level horizontal overflow, unhandled browser errors, or hydration warnings. The same donut segment used RGB `(205, 91, 108)` in Light and `(244, 137, 155)` in Dark. Dark persisted on reload, and System followed an emulated operating-system preference change.

The browser exercised keyboard dismissal and focus return in the evidence sheet, queried real source-filtered records, and searched within the current page of results. A cached Tesla run skipped synthesis. A deliberately delayed report request displayed the report skeleton and disabled the submit button while a single POST returned the existing English report. The architecture example highlighted the correct observed chapter, allowed direct navigation with Previous and Next, disabled decorative packets under reduced motion, and issued no POST requests. FastAPI and Ollama failure screens were checked by stopping the owned test backend and restarting it with an unreachable loopback Ollama endpoint. Timing and contrast checks were exploratory browser checks. No scientific evaluation of sentiment or report support was performed during this phase.

## Phase 7 · Focused scientific evaluation

On 200 single-entity SEntFiN headlines, FinBERT achieved 76.5% accuracy and 0.7687 macro F1. All five predefined routing scenarios matched their expected behavior, including simulated rate limiting and invalid model output. Qwen3 passed one of five real English report requests on the first attempt, with four repairs and no additional acceptance. The cache study measured median FinBERT request latency of 249.0 ms for new scores and 24.4 ms for reuse. Three successful report cache requests had a 43.5 ms median against 17.83 s for the one accepted new report. The resulting 409× ratio applies only to that comparison. [Full evaluation](../../evaluation/RESULTS.md)

The completed AI-assisted human review covered 15 claim entries citing three unique headlines. Ten were supported (66.67%), four partially supported (26.67%) and one unsupported (6.67%). There were zero contradicted or unassessable entries. The accepted report contributed two supported and one partially supported claim. Rejected drafts contributed eight supported, three partially supported and one unsupported claim. The 14/15 (93.33%) at-least-partially-supported rate includes incomplete support and cannot be read as factual accuracy. Repeated claims, numerical placeholders and the small, uneven groups limit the conclusions. [Claim-level results and limitations](../../evaluation/RESULTS.md#claim-level-factual-grounding) · [Scientific figure index](INDEX_CAPTURES.md#phase-7--scientific-figures)

## Phase 7.1 · Source-expansion feasibility

X timeline collection remained unavailable under the project's access and budget requirements. Offline checks confirmed the scraper's JSON wrapper and timestamp parser behavior on fixtures. A separate 14-day cached Microsoft request returned one context-only document, zero scored documents and `insufficient_data`. There is no measured X coverage or before-and-after effect. The preceding Phase 7 classification, orchestration and synthesis results concern the original evidence and remain the scientific baseline. [Feasibility methods and baseline](PHASE_7_1_SOURCE_FEASIBILITY.md)

## Phase 7.3 · Offline historical analysis

The pinned Webz.io historical snapshot retained 50 eligible dated headlines. Using one 30-day window through December 6, 2026, FinBERT and LangGraph scored 31 NVDA, nine AAPL, five TSLA, three AMZN and two MSFT headlines with zero external financial collection requests. Only NVDA reached the ten-document threshold. A single real local Qwen3 request for the NVDA run passed after one repair, with three stored citations. This demonstration measures coverage and offline execution. The Phase 7 accuracy and report acceptance measurements retain their separate scope. [Phase 7.3 methods and verification](PHASE_7_3_HISTORICAL_ANALYSIS.md)

An explicit browser regeneration submitted `regenerate=true` against the backup database. The installed Qwen3 produced numerical prose on the first response and again after the bounded repair. The backend recorded the failure under `672b257d-9028-4fa1-af4d-49ee87d56ab4`. The earlier English report `67b34978-f110-4122-8e2f-c223506c9306` remained validated and was used in the academic screenshots. The screenshots are direct captures of the running browser and preserve the original evidence period. [Screenshot index](INDEX_CAPTURES.md)
