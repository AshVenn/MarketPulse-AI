"""Render academic figures from saved measurements and annotations."""

import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import ConfusionMatrixDisplay

from .common import FIGURES, RESULTS, read_json

BLUE = "#19558c"
NAVY = "#223953"
TEAL = "#137b76"


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, dpi=300, bbox_inches="tight", pad_inches=0.24, facecolor="white")
    plt.close(fig)


def confusion(metrics):
    fig, ax = plt.subplots(figsize=(5.8, 4.8), layout="constrained")
    display = ConfusionMatrixDisplay(np.asarray(metrics["confusion_matrix"]),
                                     display_labels=[label.title() for label in metrics["labels"]])
    display.plot(ax=ax, cmap="Blues", colorbar=False, values_format="d")
    ax.set(xlabel="FinBERT prediction", ylabel="SEntFiN reference label",
           title=f"FinBERT classification on SEntFiN (n = {metrics['sample_size']})")
    save(fig, "finbert_confusion_matrix.png")


def outcomes(metrics):
    values = metrics["outcomes"]
    other = metrics["experiments"] - sum(values.values())
    if other:
        values = {**values, "Unavailable or skipped": other}
    fig, ax = plt.subplots(figsize=(7.3, 3.5), layout="constrained")
    bars = ax.barh(list(values), list(values.values()), color=[BLUE, TEAL, "#a0423b", "#737e8d"][:len(values)])
    ax.invert_yaxis()
    ax.bar_label(bars, padding=5)
    ax.set(xlim=(0, metrics["experiments"] + 0.7), xticks=range(metrics["experiments"] + 1),
           xlabel="Number of reports", title=f"Local Qwen3 validation outcomes (n = {metrics['experiments']})")
    save(fig, "qwen3_validation_outcomes.png")


def cache_comparison(metrics):
    fig, axes = plt.subplots(1, 2, figsize=(8.9, 3.5), layout="constrained")
    for ax, (component, data) in zip(axes, metrics.items(), strict=True):
        values = [data[condition] for condition in ("new", "cached")]
        for index, (value, color) in enumerate(zip(values, [BLUE, TEAL], strict=True)):
            if value["n"]:
                midpoint = value["median"]
                ax.errorbar(midpoint, index, xerr=[[midpoint - value["minimum"]], [value["maximum"] - midpoint]],
                            fmt="o", color=color, capsize=4)
                ax.annotate(f"{midpoint:.4g} s (n = {value['n']})", (midpoint, index),
                            xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9)
        ax.set(xscale="log", ylim=(1.55, -0.55), yticks=[0, 1], title=component,
               xlabel="Latency (seconds, log scale)")
        ax.set_yticklabels(["New computation", "Cached reuse"])
        ax.margins(x=0.38)
        ax.grid(axis="x", linestyle=":", alpha=0.4)
    fig.suptitle("Local computation and cache reuse\nMedian with observed minimum–maximum")
    save(fig, "cache_performance_comparison.png")


def factual_grounding(metrics):
    total = metrics["total"]
    if metrics["status"] != "complete" or not total or metrics["reviewed"] != total:
        raise ValueError("A completed claim review is required to render the factual-grounding figure.")
    rates = metrics["rates_among_reviewed"]
    counts = [result["numerator"] for result in rates.values()]
    fig, ax = plt.subplots(figsize=(7.6, 3.9), layout="constrained")
    bars = ax.barh(list(rates), counts, height=0.58,
                   color=[BLUE, TEAL, "#a0423b", "#737e8d", "#737e8d"])
    ax.invert_yaxis()
    ax.bar_label(bars, labels=[f"{count}/{total}  ({count / total:.2%})" for count in counts],
                 padding=7, color=NAVY)
    ax.set(xlim=(0, total), xticks=range(0, total + 1, 3), xlabel="Reviewed claim entries")
    ax.set_axisbelow(True)
    ax.grid(axis="x", linestyle=":", color="#c5ced9")
    ax.tick_params(axis="y", length=0, pad=9)
    ax.set_title(f"AI-assisted human review · {total} claim entries", loc="left", fontsize=11, pad=10)
    fig.suptitle("Qwen3 claim-level factual grounding", fontsize=15, fontweight="bold")
    save(fig, "qwen3_factual_grounding.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--factual-grounding-only", action="store_true",
                        help="Render the claim-level figure from completed annotation metrics")
    args = parser.parse_args()
    plt.rcParams.update({"font.size": 11, "text.color": NAVY, "axes.labelcolor": NAVY,
                         "axes.titlesize": 12, "axes.spines.top": False, "axes.spines.right": False})
    if args.factual_grounding_only:
        factual_grounding(read_json(RESULTS / "claim_annotation_metrics.json"))
        return
    confusion(read_json(RESULTS / "finbert_metrics.json"))
    outcomes(read_json(RESULTS / "synthesis_metrics.json"))
    cache_comparison(read_json(RESULTS / "cache_metrics.json"))


if __name__ == "__main__":
    main()
