# Phase 7 scientific evaluation

## 1. Objectives

The four experiments measure headline classification on external human labels, conditional workflow routing, the validity of local Qwen3 drafts under frozen evidence, and the effect of reusing existing predictions and reports on latency.

## 2. Environment

Windows, Python 3.11.9, LangGraph 1.2.25, Intel Core i5-11400H, and a GeForce RTX 3050 Ti Laptop with 4,096 MiB VRAM. Earlier verification recorded 15.84 GiB of usable RAM. FinBERT used PyTorch `2.15.0+cpu`, Transformers `5.25.1`, batch size 8 and a 128-token limit. Model indexes 0, 1 and 2 mapped to positive, negative and neutral. The weights revision was `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`. [FinBERT model and CC BY-NC-SA 4.0 weights](https://huggingface.co/ProsusAI/finbert)

Ollama `0.40.21` served `qwen3:4b-instruct` on loopback. The local GGUF Q4_K_M package was 2,497,293,803 bytes. The digest was `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`. Production requests used temperature 0.2, 4,096 context tokens, a 512-token output limit, English, a constrained JSON schema, `think=false`, and one permitted repair. A post-run Ollama observation reported 2.34 GB in VRAM out of a 3.53 GB resident allocation. [Reproduction instructions](README.md)

## 3. FinBERT classification

The original SEntFiN 1.0 CSV contained 10,753 headlines with entity-level annotations. The parser required exactly one annotated entity with a positive, negative or neutral label, grouped normalized headlines, excluded groups with inconsistent annotations and kept one original row per remaining group. This left 7,842 eligible headlines (2,362 negative, 2,652 neutral, 2,828 positive). Stratification with seed 42 sampled 200 rows before inference. The original 1,118,162-byte file was downloaded December 10, 2026 at revision `eba43610fe3cb57a3e5773cd6c037da1f8992ad5`. SHA-256 was `570af7ba58f724f3fcc414dd5ba80da5b1a3b342134d76c6ebdf53a32c54a92f`. The repository carries the MIT license. [Dataset and license](https://github.com/pyRis/SEntFiN/tree/eba43610fe3cb57a3e5773cd6c037da1f8992ad5) · [SEntFiN paper](https://arxiv.org/abs/2305.12257)

Accuracy was **76.5% (153/200)** and the majority-class baseline was 36.0%. Macro precision was **0.7794**, macro recall **0.7696** and macro F1 **0.7687**. Macro F1 averages the class-level F1 scores with equal weight. Prediction confidence is the highest softmax probability for a single example. It can be high when that prediction disagrees with the reference. The process loaded the cached model in 9.38 s and classified the 200 headlines in 5.97 s.

| Class | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| Negative | 0.8333 | 0.8333 | 0.8333 | 60 |
| Neutral | 0.6627 | 0.8088 | 0.7285 | 68 |
| Positive | 0.8421 | 0.6667 | 0.7442 | 72 |

| Reference ↓ / prediction → | Negative | Neutral | Positive |
| --- | ---: | ---: | ---: |
| Negative | 50 | 6 | 4 |
| Neutral | 8 | 55 | 5 |
| Positive | 2 | 22 | 48 |

Positive-to-neutral was the largest off-diagonal cell (22 of 47 errors). These examples show five error types with high-confidence predictions. The last column contains hypotheses about the text. [Confusion matrix](../data/phase7-evaluation/figures/finbert_confusion_matrix.png)

| SEntFiN ID and headline | Reference → prediction | Confidence | Plausible explanation |
| --- | --- | ---: | --- |
| 9773 · Stay away from PSU banks until reforms kick in: Nitin Raheja | Negative → neutral | 0.917 | Conditional advice implies risk without reporting a realized loss. |
| 3953 · Easy ride over for shipping companies, global slowdown a drag | Negative → positive | 0.775 | “Easy ride” can sound positive without the reversal and slowdown. |
| 7364 · SKS Microfinances now the toast of smart investors | Positive → neutral | 0.939 | The positive signal is idiomatic and contains no explicit financial result. |
| 1743 · Delisting buzz fuels Gillette stock surge | Positive → negative | 0.872 | Delisting suggests risk while the reference can emphasize the share-price surge. |
| 972 · Sebi Chairman UK Sinha expects healthy IPO market in 2016 | Neutral → positive | 0.939 | The positive adjective refers to the IPO market. The annotation targets Sebi. |

FinBERT was fine-tuned on Financial PhraseBank. A Unicode, case, punctuation and whitespace-normalized comparison against 4,835 unique texts from PhraseBank's 50%-agreement file found zero exact normalized matches in the sample or in the eligible pool. The check cannot rule out semantic duplicates or pretraining exposure. A headline's overall tone can differ from sentiment toward its one annotated entity. [FinBERT model card](https://huggingface.co/ProsusAI/finbert) · [PhraseBank reference](https://huggingface.co/datasets/takala/financial_phrasebank)

## 4. LangGraph adaptive routing

All five predefined scenarios matched the expected node order and outcome. The compiled workflow has 14 nodes including start and end, and 21 transitions. State carries the request, evidence counts, source failures, attempted scores and report work. Nodes act on that state. Ordinary edges advance the flow, while conditional edges select a route using predefined criteria. A healthy automatic run may collect once and perform one GDELT recency follow-up. Synthesis is optional and the repair budget is one. The LLM writes prose and the graph makes deterministic routing decisions from the available state. [Compiled graph](../docs/agent-workflow.md) · [Actual traces](../data/phase7-evaluation/results/agent_traces.json)

| Scenario | Expected and observed route | Observed result |
| --- | --- | --- |
| Stored Microsoft scores, real | Inspect → aggregate → assess → prepare | Reused five scores without collection or inference. The sample warning remained. |
| Missing scores, real FinBERT on a copy | Inspect → score → aggregate → assess → prepare | Scored five headlines in one CPU batch without collection. The sample warning remained. |
| Empty Tesla evidence, real | Inspect → aggregate → assess → prepare → synthesis gate → finalize | Zero scored documents and LLM calls. Synthesis skipped. Microsoft could synthesize from five scores with the insufficient-data limitation. |
| GDELT rate limit, controlled HTTP | Inspect → collect → inspect → aggregate → assess → prepare | Kept five scores. The first run made one GDELT HTTP request and the second entered cooldown. Neither attempted a follow-up. |
| Invalid draft, controlled Ollama | Generate → validate → repair → validate → finalize | The unknown citation and invalid repair JSON were rejected. Two mock chat calls, a persisted failed report, and unchanged frozen evidence. |

## 5. Qwen3 grounding and validation

Five forced English generations reused archived Microsoft run `2386bfba-dab9-4b14-8fda-e876f1aa71ad`, covering October 19 through December 3, 2026 (UTC). The backup also contained validated historical English report `67b34978-f110-4122-8e2f-c223506c9306`. The run had 13 available documents, five eligible and scored, three negative and two neutral. Mean sentiment was −0.531804, mean confidence 0.926455 and eligible coverage 100%. All five scored items lacked publication dates. The run remained `insufficient_data` against a threshold of ten. The production prompt supplied eight records including three context-only entries and masked headline numerals.

| Measure | Observed numerator / denominator |
| --- | ---: |
| Experiments with an initial generation call | 5/5 |
| Accepted on first attempt | 1/5 |
| Accepted after all permitted attempts | 1/5 |
| Required a repair | 4/5 |
| Accepted among repaired reports | 0/4 |
| Responses parsed as JSON | 9/9 |
| Draft citation ID occurrences in the prompt allowlist | 70/70 |
| Accepted citation URLs matching saved evidence and parsing as HTTP(S) | 3/3 |
| Drafts without detectable numerical prose | 1/9 |
| Reports retaining exact backend statistics | 5/5 |
| Reports retaining original and mandatory limitations | 5/5 |
| Failed reports | 4/5 |
| Skipped reports | 0/5 |

Experiment 2 passed immediately. Experiments 1, 3, 4 and 5 failed after one repair each. All eight rejected drafts triggered the numerical prose guard, and one repair also failed the English-language heuristic. All nine drafts were retained and had distinct raw text. They still shared the same evidence and task, so variation in text does not imply coverage of different financial conditions. The URL check matched identity against stored evidence and did not probe publisher availability. Controlled mutations rejected an unknown citation, numeric prose, a missing field, invalid JSON and a truncated response. [Raw responses and outcomes](../data/phase7-evaluation/results/synthesis_raw_outputs.json) · [Validation figure](../data/phase7-evaluation/figures/qwen3_validation_outcomes.png)

### Claim-level factual grounding

The **AI-assisted human factual-grounding review** is complete (15/15). The procedure used human judgments with AI assistance and did not include fully independent human annotation. The worksheet sampled three claims from the accepted report and twelve from rejected drafts, all citing just three unique headlines. Three exact claim texts occurred twice across experiments. The counts below use the 15 worksheet entries as their denominator, including repetitions. [Completed worksheet](../data/phase7-evaluation/results/claim_annotation.csv) · [Annotation metrics](../data/phase7-evaluation/results/claim_annotation_metrics.json)

| Judgment | Overall | Accepted report | Rejected drafts |
| --- | ---: | ---: | ---: |
| Supported | 10/15 (66.67%) | 2/3 | 8/12 |
| Partially supported | 4/15 (26.67%) | 1/3 | 3/12 |
| Unsupported | 1/15 (6.67%) | 0/3 | 1/12 |
| Contradicted | 0/15 (0%) | 0/3 | 0/12 |
| Not assessable | 0/15 (0%) | 0/3 | 0/12 |
| At least partially supported | 14/15 (93.33%) | 3/3 | 11/12 |

Both accepted and rejected outputs contained partially supported claims. For example, the accepted report interpreted a share price below its record high as underperformance relative to the broader market. A benchmark and comparison period would be needed to support that inference. Numerical placeholders limited verification of exact quantities, even where a headline supported the direction of change. The small, uneven groups and repeated claims provide insufficient evidence for a statistically reliable difference between accepted and rejected outputs. The 93.33% value is the share of worksheet entries judged at least partially supported. It includes incomplete support and cannot be interpreted as factual accuracy. Citation identifier validity confirms reference identity. Semantic factual support requires examining the cited evidence. Hallucinations remain possible after automated structural validation. [Factual-grounding figure](../data/phase7-evaluation/figures/qwen3_factual_grounding.png)

## 6. Cache performance

These timings measure the production API operations in-process, including loopback HTTP to Ollama. FinBERT used the same five items with warmed weights and three new/cached pairs. Qwen3 used the same run and cache key. The successful generation reused 665 prompt tokens within Ollama. All three cache hits returned validated Phase 7 report `d0cd61bb-bd8b-4f72-bb7e-0c65c8c5c698` with zero chat calls. Cache requests still obtained the model identity. [Raw timings](../data/phase7-evaluation/results/cache_benchmarks.csv) · [Performance figure](../data/phase7-evaluation/figures/cache_performance_comparison.png)

| Operation | n | Mean (s) | Median (s) | Min (s) | Max (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| FinBERT new scoring | 3 | 0.2970 | 0.2490 | 0.2356 | 0.4065 |
| FinBERT stored predictions | 3 | 0.0260 | 0.0244 | 0.0230 | 0.0305 |
| Qwen3 successful generation | 1 | 17.8252 | 17.8252 | 17.8252 | 17.8252 |
| Qwen3 validated report reuse | 3 | 0.0642 | 0.0435 | 0.0374 | 0.1117 |
| Qwen3 failed generations, excluded from speedup | 4 | 42.1684 | 40.7474 | 35.7406 | 51.4381 |

Median latency ratios were 10.20× (90.20% reduction) for FinBERT and 409.49× (99.76% reduction) for Qwen3. The Qwen3 ratio compares one accepted new generation with three cached requests and applies only to these measurements. The accepted Phase 7 report generated at 19.15 tokens/s. Earlier standalone, accepted French, accepted French regeneration and accepted English runs measured 26.67, 21.96, 20.20 and 22.43 tokens/s, respectively. The previous English report took 13.922 s at the Ollama HTTP layer. Prompts, output lengths and cache conditions differed. [Historical measurements](../docs/rapport/RESULTATS_EXPERIMENTAUX.md)

## 7. Discussion and limitations

The classification study uses a limited single-entity sample and has no trained comparator. The overlap screen cannot exclude broader leakage. Five routing scenarios demonstrate selected behaviors, including simulated failures, without measuring comparative performance against a fixed pipeline or live source availability. The frozen report evidence is small, lacks known publication dates for scored items, and describes a historical sample. Qwen3 trials shared one prompt configuration and evidence package. Acceptance and claim support may vary with other companies, time windows or runs. Timings describe one laptop and a small number of operations.

## 8. Conclusion

FinBERT classified 153 of 200 externally labeled headlines correctly. The five tested routes terminated as expected. The synthesis gate caught repeated numerical violations and produced one structurally valid report. The completed assisted review found ten fully supported claims, four partially supported claims and one unsupported claim. Cache reuse avoided repeated model calls in both workflows. Phase 7 is complete and provides the evidence for Phase 8. [Defense preparation](../docs/DEFENSE_PREPARATION.md)
