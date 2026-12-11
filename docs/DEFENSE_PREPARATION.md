# MarketPulse AI defense preparation

## The application and its agent

1. **What problem does it solve?** It collects company news and filing context, classifies eligible headline sentiment, and produces a cited overview that shows coverage and uncertainty.
2. **Why is it agentic?** One workflow chooses whether to reuse scores, collect evidence, score new headlines, finish with a warning or generate a report according to the available evidence.
3. **Why LangGraph?** It makes conditional transitions explicit and records the route for inspection. The compiled graph has 14 nodes including start and end, and 21 transitions.
4. **What are states, nodes, edges and conditional edges?** State holds the request, counts, evidence and trace. Nodes perform operations. Edges connect nodes and conditional edges select a destination from the state.
5. **Is it autonomous or rule-driven?** Routing is rule-driven and adapts to state. Qwen3 writes the report. Python chooses collection, scoring, repair and termination.
6. **Why use both FinBERT and Qwen3?** FinBERT assigns three comparable class probabilities to headlines. Qwen3 generates text from selected evidence. Python attaches the actual metrics and citation URLs.

## Sentiment classification

7. **Why FinBERT instead of ordinary BERT?** ProsusAI FinBERT is adapted to finance and has a fine-tuned three-class sentiment head. Phase 7 evaluated FinBERT alone and provides no measured advantage over a separate BERT baseline.
8. **What happens during inference?** The tokenizer encodes each headline. CPU inference passes tokens through BERT and its classifier head, producing three logits. No training occurs.
9. **How are probabilities calculated?** Softmax exponentiates the logits and normalizes them across the three classes. The model configuration maps the class indexes to positive, negative and neutral.
10. **How is sentiment score calculated?** `P(positive) − P(negative)`, on a −1 to +1 scale. A predicted neutral headline can still have a small signed score.
11. **What is prediction confidence?** The highest of the three probabilities. The winning class supplies the predicted label.
12. **What is the difference between confidence and accuracy?** Confidence refers to one prediction. Accuracy measures correctness against human reference labels across a sample. One wrong prediction in Phase 7 had confidence around 0.94.
13. **How was FinBERT evaluated?** The existing CPU model classified 200 stratified single-entity SEntFiN headlines. Accuracy was 76.5% and macro F1 was 0.7687.
14. **What is a confusion matrix?** Rows are reference labels and columns are predictions. The diagonal gives correct counts. The largest error cell was positive classified as neutral, with 22 headlines.
15. **Why SEntFiN instead of Financial PhraseBank?** The model was fine-tuned on PhraseBank. Phase 7 used external SEntFiN data and found zero normalized exact matches against the PhraseBank reference, with broader training overlap still uncertain.

## Collection, workflow and persistence

16. **How is financial information collected?** Source adapters query enabled sources. The current workflow uses GDELT headlines and SEC EDGAR context according to company configuration, then normalizes, filters and deduplicates the records with provenance.
17. **Why are SEC EDGAR records context-only?** These records give filing identifiers and metadata without sufficient substantive text for financial polarity. They remain available for evidence context.
18. **How does the agent handle insufficient evidence?** It labels the result and keeps the usable data. Microsoft had five usable scores below the ten-item threshold. Tesla had zero and skipped generation.
19. **What happens when GDELT returns HTTP 429?** The adapter honors the retry delay or local cooldown. The workflow keeps stored evidence and suppresses a follow-up. A controlled second run made no new GDELT HTTP attempt.
20. **What is SQLite's role?** SQLite stores articles, source observations, model predictions, run traces and reports locally. The report points to its saved workflow run.
21. **Why reuse stored predictions?** A matching model revision, text hash and token limit identify valid previous work. Warm median response time for five items fell from 249.0 ms to 24.4 ms in Phase 7.
22. **Why reuse reports?** The application reuses a validated report with matching evidence, prompt, language, generation settings and model digest. Three cache hits returned the same report without a chat request. The observed 409× ratio compares one accepted new generation with three cached requests and applies only to those timings.

## Local synthesis and scientific limits

23. **What is Ollama?** It serves an installed local model over loopback HTTP and handles model loading and inference.
24. **What is Qwen3?** It is the language-model family used for synthesis. The project used the installed instruction-tuned `qwen3:4b-instruct` variant.
25. **Why a local 4B model?** It fits the project's zero-paid-API budget and runs on the development laptop. One accepted Phase 7 report used 17.83 s at about 19.15 generated tokens/s. Acceptance varied across attempts.
26. **What are GGUF and Q4_K_M?** GGUF packages model weights and metadata. Q4_K_M is a mixed quantization format based primarily on four-bit weight blocks. It limits memory and disk use.
27. **How does evidence grounding work?** `build_prompt` supplies selected headlines, evidence IDs, FinBERT labels and limitations. Each ID maps to a saved record and URL.
28. **How does the system reduce hallucinations?** It constrains the JSON schema and allowed citation IDs, checks prose, and keeps statistics and links under backend control. Hallucinations and overinterpretation remain possible after structural validation.
29. **What does automated validation check?** Completion, required JSON fields, citation IDs, language, forbidden URLs and detectable numbers in generated prose. Backend statistics and limitation preservation were also checked in Phase 7.
30. **What happens when validation fails?** An invalid draft can trigger one correction prompt based on the same evidence. A second failure is saved while the evidence remains available. Four of five Phase 7 runs reached this failure path.
31. **Does a valid citation guarantee a correct claim?** No. A valid ID confirms reference identity. In the completed AI-assisted human review, 10/15 claims were fully supported, 4/15 partially supported and 1/15 unsupported. Both accepted and rejected outputs contained partially supported claims. The combined 14/15 (93.33%) describes at-least-partial support in this worksheet. Calling it factual accuracy would overstate what was measured.
32. **Is this RAG?** It augments generation with evidence retrieved from SQLite using explicit company and evidence rules. It uses no embeddings or vector database.
33. **How does sentiment differ from company performance?** The classifier measures tone in selected headlines. Revenue, profitability and market returns require separate data and validation.
34. **What are the main limitations?** The worksheet covers 15 claim entries citing three unique headlines, with repeated claims and numerical placeholders that limit verification. Human judgments used AI assistance. An independent review and larger, balanced sample would be needed to compare accepted and rejected outputs reliably. FinBERT's overlap check is limited, and timings come from one laptop.
35. **What would you improve?** Add independent reviewers, broaden the evidence and companies, review unique claims across more outputs, and test whether prompt or validation changes improve claim support.

## Source files to explain at the defense

| File | Read first |
| --- | --- |
| [Collection service](../backend/app/services/collection.py) and [preprocessing](../backend/app/services/preprocessing.py) | Normalization, filtering, deduplication and evidence provenance |
| [FinBERT inference](../backend/app/services/finbert.py) and [sentiment service](../backend/app/services/sentiment.py) | Model load, probabilities, scoring, reuse and aggregation |
| [Agent state](../backend/app/agents/state.py) and [workflow](../backend/app/agents/workflow.py) | State, graph construction, evidence-dependent routing and the trace |
| [Synthesis rules](../backend/app/services/synthesis.py) and [synthesis nodes](../backend/app/agents/synthesis_nodes.py) | Prompt construction, validation, repair and finalization |
| [Prediction storage](../backend/app/sentiment_repository.py) and [report storage](../backend/app/report_repository.py) | Cache identity, SQLite and historical results |
| [Evaluation results](../evaluation/RESULTS.md) and [reproduction commands](../evaluation/README.md) | Observations, denominators and limitations to report orally |

## Phase 7.1 source feasibility

1. **Why consider Twitter/X?** Dated financial publisher posts could supplement GDELT when it rate-limits requests and provide more analyzable text than filing metadata. The X access requirements prevented a live trial, so the source was not added.
2. **Why restrict collection to established publishers?** An ownership-verified allowlist would provide traceable provenance and reduce promotional or irrelevant traffic. Such a list would still reflect publisher selection bias.
3. **How would you obtain the publication date?** The audited scraper reads the post's `time[datetime]` value. An offline fixture confirmed the parser behavior. Live reliability remains unverified.
4. **How would `lookback_days` work for posts?** Use the original timezone-aware timestamp normalized to UTC and one reference time per run. Exclude undated, future and out-of-window posts. A bounded timeline provides partial coverage.
5. **How would you avoid duplicate news?** Match post IDs and canonical URLs, exclude ordinary reposts, and reuse matching article identities while preserving source observations.
6. **What happens when Twitter becomes unavailable?** It is currently unavailable and unregistered. A future collector would return its own failure while the workflow continues with other evidence.
7. **Can FinBERT reliably classify Twitter posts?** That requires a separately labeled test. The 76.5% result was measured on SEntFiN headlines. Cashtags, informal and truncated text, and multiple companies can change the task.
8. **Do ten posts guarantee reliable analysis?** Ten is an indicative volume threshold. Distinct events, independent coverage, valid dates and useful citations still matter.

[Phase 7.1 feasibility evidence](rapport/PHASE_7_1_SOURCE_FEASIBILITY.md)

## Phase 7.3 historical analysis

1. **Why add historical analysis?** It gives a reproducible evidence set when current feeds are sparse. The Webz.io snapshot supplied 31 eligible NVIDIA headlines in a fixed window.
2. **Why did you stop testing Twitter/X and RSS?** X requires permission for scraping, and the permitted RSS checks did not reach the ten-item threshold. NVIDIA RSS added two eligible releases.
3. **How do live and historical modes differ?** Live analysis uses a present-time window and live-source records. Historical analysis uses imported records within a selected past window.
4. **What does collection mode control?** It decides whether the workflow may request financial sources. Historical analysis forces cached-only.
5. **What is the reference date?** It is the final UTC calendar day included in the historical analysis. It is separate from import and execution times.
6. **How does lookback work?** A 30-day lookback through December 6 includes November 7 through December 6, 2026 inclusive.
7. **How do you prevent later evidence from entering?** The repository filters imported publication dates before predictions or aggregates are selected. The same saved window controls the Qwen3 evidence and citation allowlist.
8. **How do you avoid duplicate imports?** The preparation step checks normalized titles, canonical URLs and dataset IDs within each ticker. SQLite uses historical identities separately from live records. The second import added zero rows.
9. **How does LangGraph adapt?** It inspects the selected evidence, scores missing predictions or reuses them, and assesses the sample. An empty historical window terminates without collection or an unsupported report.
10. **Why is the analysis reproducible?** Four pinned archives have checksums, the selection rules are deterministic, and the saved run records its scope. New Qwen3 prose may still vary.
11. **Can it work without financial news APIs?** Yes. After the dataset and models are present, historical execution uses SQLite and local inference. The demonstration recorded zero external news requests.
12. **Is this a financial backtest?** It analyzes fixed historical evidence. Pretraining may include later information, and Phase 7.3 did not evaluate forecasts or returns.
13. **Did import improve FinBERT accuracy?** The import increased available evidence. The 76.5% accuracy remains the earlier SEntFiN result.
14. **What limitations remain?** Publisher selection and syndication can correlate coverage. Dates and links come from the dataset, and missing links reduce verification. The accepted historical report passed automated checks after a repair. Semantic support remains a separate judgment.

[Historical dataset and measured demonstration](rapport/PHASE_7_3_HISTORICAL_ANALYSIS.md)
