# Graphe d'orchestration MarketPulse AI

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	inspect_data(inspect_data)
	collect(collect)
	analyze_sentiment(analyze_sentiment)
	aggregate(aggregate)
	assess_evidence(assess_evidence)
	collect_follow_up(collect_follow_up)
	prepare_evidence(prepare_evidence)
	persist_evidence(persist_evidence)
	generate_synthesis(generate_synthesis)
	validate_synthesis(validate_synthesis)
	repair_synthesis(repair_synthesis)
	finalize_report(finalize_report)
	__end__([<p>__end__</p>]):::last
	__start__ -.-> generate_synthesis;
	__start__ -.-> inspect_data;
	aggregate --> assess_evidence;
	analyze_sentiment --> aggregate;
	assess_evidence -. &nbsp;expand_with_recency&nbsp; .-> collect_follow_up;
	assess_evidence -. &nbsp;finalize&nbsp; .-> prepare_evidence;
	collect --> inspect_data;
	collect_follow_up --> inspect_data;
	generate_synthesis -.-> finalize_report;
	generate_synthesis -.-> validate_synthesis;
	inspect_data -. &nbsp;use_stored&nbsp; .-> aggregate;
	inspect_data -. &nbsp;score_missing&nbsp; .-> analyze_sentiment;
	inspect_data -. &nbsp;collect_first&nbsp; .-> collect;
	persist_evidence --> generate_synthesis;
	prepare_evidence -.-> __end__;
	prepare_evidence -.-> persist_evidence;
	repair_synthesis -.-> finalize_report;
	repair_synthesis -.-> validate_synthesis;
	validate_synthesis -.-> finalize_report;
	validate_synthesis -.-> repair_synthesis;
	finalize_report --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```
