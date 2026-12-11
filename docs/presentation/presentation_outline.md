# MarketPulse AI presentation outline

How can an AI-driven agent transform heterogeneous, limited and potentially unreliable financial information into structured, evidence-grounded market sentiment intelligence?

The research objective is to design and evaluate a local workflow that transforms uneven financial coverage into traceable headline sentiment and evidence-grounded interpretation. The 30-minute plan reserves four minutes for slides 20–21. Appendix slides are outside that allocation.

| Slide | Title | Time | Question | Takeaway | Transition |
| --- | --- | ---: | --- | --- | --- |
| 01 | MarketPulse AI | 0:30 | What research problem motivates the project? | The project studies how evidence quality and workflow decisions affect financial sentiment intelligence. | Begin with the sources of uncertainty in everyday financial coverage. |
| 02 | Why is financial information difficult to interpret? | 1:05 | Why is raw financial coverage hard to use? | Articles and filings arrive with different formats, dates and coverage. | Define what we want to infer from a usable headline. |
| 03 | What does financial sentiment measure? | 1:00 | What do positive, negative and neutral mean? | The label describes the tone expressed toward a company in selected evidence. | Move from classifying individual headlines to designing a complete evidence workflow. |
| 04 | From financial data to financial intelligence | 1:25 | What is the central research question? | Reliable interpretation depends on evidence screening and state-dependent decisions. | Identify what each source can contribute to those decisions. |
| 05 | Selecting financial information sources | 1:05 | Why use both GDELT and SEC EDGAR? | GDELT supplies discoverable headlines. SEC EDGAR supplies official filing context. | Follow both inputs through the evidence quality checks. |
| 06 | Can every collected document be analyzed? | 1:20 | How does the application build comparable evidence? | The pipeline screens relevance, time, duplication and text eligibility before scoring. | Choose a classifier for the evidence that survives screening. |
| 07 | Why FinBERT? | 1:10 | Which classifier fits this local financial NLP task? | A pretrained financial encoder supplies three-class probabilities with local CPU inference. | Trace the transformation from tokens to the score seen by the dashboard. |
| 08 | Inside financial sentiment classification | 1:30 | How does one actual prediction become a label and score? | The label, signed polarity score and confidence capture different properties. | Ask what the application should do when a prediction is already available. |
| 09 | Why is a fixed pipeline insufficient? | 1:00 | Which operations can depend on observed evidence? | A state-dependent workflow can avoid redundant collection, scoring and generation. | Show how LangGraph represents those decisions. |
| 10 | LangGraph decisions and actions | 1:35 | How does state determine the route? | Deterministic Python conditions select among predefined branches and bound retries. | Explain how the optional synthesis step uses Qwen3. |
| 11 | Why Qwen3 and Ollama? | 1:15 | Why add local generation after classification? | Qwen3 writes an interpretation from supplied evidence. Ollama provides local execution. | Bring the source, data, AI and application layers into one architecture. |
| 12 | Complete system architecture | 1:05 | How do ingestion, inference and the dashboard connect? | A single orchestrator coordinates local services over traceable stored evidence. | Describe the sourcing constraints that shaped the final design. |
| 13 | When financial evidence is unavailable | 1:35 | What did the system do when live coverage fell short? | Access restrictions and sparse results led to a fixed historical alternative. | Show exactly what the historical snapshot contributes. |
| 14 | Historical analysis as a reproducible alternative | 1:40 | What changes when the window and evidence are frozen? | Only NVIDIA met the ten-document threshold in the selected historical window. | Forward the frozen evidence through the same synthesis safeguards. |
| 15 | Can we trust generated financial intelligence? | 1:45 | What happens when a draft fails a safeguard? | Validation bounds format, references and numerical prose. Supporting evidence still needs review. | Evaluate FinBERT, orchestration and generation using separate measurements. |
| 16 | Evaluating FinBERT on SEntFiN | 1:30 | How well do predictions match the held-out reference labels? | FinBERT reached 76.5% accuracy and 0.7687 macro F1 on 200 selected headlines. | Check whether the workflow responds correctly to changing evidence state. |
| 17 | Evaluating adaptive orchestration | 1:05 | Did predefined situations follow the expected branches? | All five scenarios matched expected routes, including two controlled failure cases. | Examine the quality of generated reports independently of routing correctness. |
| 18 | Evaluating generative reliability | 1:30 | What do valid citations tell us about factual support? | One of five reports passed structural validation. Ten of fifteen reviewed entries were fully supported. | Show why reusing a validated output matters for local inference. |
| 19 | Computational efficiency through reuse | 0:55 | What work did caching actually avoid? | On the measured laptop, reuse avoided both repeated classification and repeated local generation. | Show where users can see cached evidence, traces and reports in the dashboard. |
| 20 | From architecture to application | 0:45 | How can a reader inspect the evidence behind a result? | The dashboard exposes the evidence window, scores, execution trace and source links. | Follow a historical NVIDIA run from selection to the saved report. |
| 21 | Demonstration of historical NVIDIA analysis | 3:15 | Can the application reproduce the NVIDIA evidence and route? | A cached-only run reuses 31 predictions and opens an existing validated report. | Return to the question of what the workflow can decide by itself. |
| 22 | How autonomous is MarketPulse AI? | 2:00 | Is it an autonomous agent or an adaptively orchestrated workflow? | The project exhibits bounded operational autonomy through deterministic, state-dependent orchestration. | Invite questions about the model configuration, evaluation design or workflow graph. |

## Historical NVIDIA demonstration

1. Start the local API and dashboard with the saved Phase 7.3 database.
2. Select NVDA, Historical, December 6, 2026 UTC and a 30-day lookback.
3. Open Market News to inspect publication dates, publisher and original article links.
4. Open AI Agent, set the maximum to 50 and run cached-only with synthesis off.
5. Show 31 reused predictions, zero new scores and the actual execution trace.
6. Open the saved validated report and inspect a citation. If local services fail, use the actual overview and execution screenshots on slides 20–21.

## Technical appendix

- A. **FinBERT technical configuration**. The project pins pretrained weights and chooses only runtime settings.
- B. **Qwen3 runtime and resource constraints**. Package metadata, application settings and measured resource use are separate.
- C. **Complete compiled LangGraph workflow**. The compiled graph contains 14 nodes, including start and end, and 21 transitions.
- D. **Evaluation metrics and formulas**. The classification metrics, per-document outputs and latency ratios use different denominators.
- E. **Evidence grounding and validation**. The accepted Microsoft report contained a partially supported market comparison.
- F. **Historical time filtering and cache identity**. Publication time determines historical eligibility and saved run identity scopes report reuse.
- G. **References and reproducibility**. The implementation, references, measured outputs and local demo commands are traceable.
