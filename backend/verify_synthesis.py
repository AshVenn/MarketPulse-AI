"""Affiche un rapport réel obtenu par l'API locale."""

import argparse
from textwrap import fill

import httpx

MICROSOFT_RUN = "2386bfba-dab9-4b14-8fda-e876f1aa71ad"


def print_report(report):
    stats = report["verified_statistics"]
    mean = stats["mean_sentiment"]
    mean_text = f"{mean:+.6f}" if mean is not None else "indisponible"
    coverage = stats["coverage"]
    coverage_text = f"{coverage:.0%}" if coverage is not None else "indisponible"
    print(f"{report['company']} ({report['ticker']}) | {report['model_name']} | {report['model_digest'] or 'digest inconnu'}")
    print(f"Période UTC : {report['period_start']} à {report['period_end']}")
    print(f"Sentiment : {stats['scored_documents']} titres scorés, "
          f"{stats['positive']} positifs, {stats['negative']} négatifs, {stats['neutral']} neutres")
    print(f"Moyenne : {mean_text} | Couverture : {coverage_text} | Preuves : {report['evidence_status']}")
    print(f"Statut : {report['generation_status']} | Validation : {report['validation_status']}")
    draft = report["synthesis"]
    if draft:
        print("\n" + fill(draft["executive_summary"], width=108))
        for section, label in (("key_findings", "Constats"), ("sentiment_drivers", "Facteurs de sentiment"),
                               ("risk_factors", "Risques")):
            if draft[section]:
                print("\n" + label)
            for claim in draft[section]:
                print(fill(f"- {claim['text']} [{', '.join(claim['citations'])}]", width=108))
        print("\nSources")
        for identifier, citation in report["citations"].items():
            print(f"- {identifier} {citation['publisher'] or citation['source']} — {citation['url']}")
    print("\nLimites")
    for text in report["mandatory_limitations"]:
        print("- " + text)
    if report["validation_errors"]:
        print("Vérifications : " + " / ".join(report["validation_errors"]))
    print(f"Rapport : {report['report_id']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--run-id", default=MICROSOFT_RUN)
    parser.add_argument("--report-id")
    args = parser.parse_args()
    with httpx.Client(base_url=args.base, timeout=260, trust_env=False) as client:
        if args.report_id:
            result = client.get(f"/api/reports/{args.report_id}")
        else:
            result = client.post(f"/api/reports/generate/{args.run_id}", params={"language": "fr"})
        print_report(result.raise_for_status().json())


if __name__ == "__main__":
    main()
