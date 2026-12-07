"""Display a saved or newly generated report from the local API."""

import argparse
from textwrap import fill

import httpx

MICROSOFT_RUN = "2386bfba-dab9-4b14-8fda-e876f1aa71ad"


def print_report(report):
    stats = report["verified_statistics"]
    mean = stats["mean_sentiment"]
    mean_text = f"{mean:+.6f}" if mean is not None else "unavailable"
    coverage = stats["coverage"]
    coverage_text = f"{coverage:.0%}" if coverage is not None else "unavailable"
    print(f"{report['company']} ({report['ticker']}) | {report['model_name']} | {report['model_digest'] or 'unknown digest'}")
    print(f"UTC period: {report['period_start']} to {report['period_end']}")
    print(f"Sentiment: {stats['scored_documents']} scored headlines, "
          f"{stats['positive']} positive, {stats['negative']} negative, {stats['neutral']} neutral")
    print(f"Mean: {mean_text} | Coverage: {coverage_text} | Evidence: {report['evidence_status']}")
    print(f"Status: {report['generation_status']} | Validation: {report['validation_status']}")
    draft = report["synthesis"]
    if draft:
        print("\n" + fill(draft["executive_summary"], width=108))
        for section, label in (("key_findings", "Findings"), ("sentiment_drivers", "Sentiment drivers"),
                               ("risk_factors", "Risks")):
            if draft[section]:
                print("\n" + label)
            for claim in draft[section]:
                print(fill(f"- {claim['text']} [{', '.join(claim['citations'])}]", width=108))
        print("\nSources")
        for identifier, citation in report["citations"].items():
            print(f"- {identifier} {citation['publisher'] or citation['source']} — {citation['url']}")
    print("\nLimitations")
    for text in report["mandatory_limitations"]:
        print("- " + text)
    if report["validation_errors"]:
        print("Validation checks: " + " / ".join(report["validation_errors"]))
    print(f"Report: {report['report_id']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--run-id", default=MICROSOFT_RUN)
    parser.add_argument("--report-id")
    parser.add_argument("--language", choices=("en", "fr"), default="en")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base, timeout=260, trust_env=False) as client:
        if args.report_id:
            result = client.get(f"/api/reports/{args.report_id}")
        else:
            result = client.post(f"/api/reports/generate/{args.run_id}", params={"language": args.language})
        print_report(result.raise_for_status().json())


if __name__ == "__main__":
    main()
