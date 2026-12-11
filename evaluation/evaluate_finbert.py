"""Evaluate the installed CPU FinBERT on a stratified single-entity SEntFiN sample."""

import argparse
import ast
import csv
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
from importlib.metadata import version
from time import perf_counter

import httpx

from backend.app.config import Settings
from backend.app.services.finbert import MODEL_NAME, FinBERT

from .common import DATASETS, RESULTS, read_json, write_csv, write_json

REVISION = "eba43610fe3cb57a3e5773cd6c037da1f8992ad5"
DATASET_URL = f"https://raw.githubusercontent.com/pyRis/SEntFiN/{REVISION}/SEntFiN.csv"
PHRASEBANK_URL = ("https://huggingface.co/datasets/takala/financial_phrasebank/resolve/main/"
                  "data/FinancialPhraseBank-v1.0.zip")
LABELS = ["negative", "neutral", "positive"]


def obtain(url, filename):
    DATASETS.mkdir(parents=True, exist_ok=True)
    path = DATASETS / filename
    metadata = path.with_suffix(path.suffix + ".json")
    if not (path.exists() and metadata.exists()):
        response = httpx.get(url, follow_redirects=True, timeout=25)
        response.raise_for_status()
        content = response.content
        path.write_bytes(content)
        write_json(metadata, {"url": url, "download_date": datetime.now().astimezone().date().isoformat(),
                              "bytes": len(content), "sha256": sha256(content).hexdigest()})
    record = read_json(metadata)
    if record["url"] != url or record["sha256"] != sha256(path.read_bytes()).hexdigest():
        raise ValueError(f"Cached dataset metadata does not match {path}")
    return path, record


def normalized(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


def annotation(text):
    try:
        node = ast.parse(text, mode="eval").body
        if not isinstance(node, ast.Dict) or len(node.keys) != 1:
            return None
        entity, label = ast.literal_eval(node.keys[0]), ast.literal_eval(node.values[0])
        if isinstance(entity, str) and entity.strip() and label in LABELS:
            return entity.strip(), label
    except (ValueError, SyntaxError, TypeError):
        pass
    return None


def prepare(path):
    groups = defaultdict(list)
    total = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not {"S No.", "Title", "Decisions"} <= set(rows.fieldnames or []):
            raise ValueError(f"Unexpected SEntFiN columns: {rows.fieldnames}")
        for row in rows:
            total += 1
            title = (row["Title"] or "").strip()
            key = normalized(title)
            if key:
                groups[key].append((row["S No."], title, annotation(row["Decisions"] or "")))
    eligible = []
    for group in groups.values():
        identifier, title, decision = group[0]
        if decision and all(row[2] == decision for row in group):
            eligible.append({"dataset_id": identifier, "headline": title,
                             "entity": decision[0], "reference_label": decision[1]})
    return total, eligible


def phrasebank_overlap(sample, eligible):
    from zipfile import ZipFile

    try:
        path, provenance = obtain(PHRASEBANK_URL, "FinancialPhraseBank-v1.0.zip")
    except httpx.HTTPError as error:
        return {"status": "unverified", "reason": str(error)}
    with ZipFile(path) as archive:
        member = next(name for name in archive.namelist() if name.endswith("/Sentences_50Agree.txt")
                      and not name.startswith("__MACOSX"))
        lines = archive.read(member).decode("latin-1").splitlines()
    reference = {normalized(line.rsplit("@", 1)[0]) for line in lines if "@" in line}
    sample_matches = [row["dataset_id"] for row in sample if normalized(row["headline"]) in reference]
    return {"status": "checked", "source": provenance, "normalized_reference_texts": len(reference),
            "sample_matching_ids": sample_matches,
            "eligible_matches": sum(normalized(row["headline"]) in reference for row in eligible)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download-only", action="store_true")
    args = parser.parse_args()
    path, provenance = obtain(DATASET_URL, "SEntFiN.csv")
    total, eligible = prepare(path)
    from sklearn.model_selection import train_test_split

    sample, _ = train_test_split(eligible, train_size=200, random_state=42,
                                 stratify=[row["reference_label"] for row in eligible])
    write_csv(DATASETS / "finbert_test_sample.csv", sample)
    overlap = phrasebank_overlap(sample, eligible)
    if args.download_only:
        print(f"Verified {total} dataset rows and saved {len(sample)} sampled headlines.")
        return

    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
    import torch

    settings = Settings()
    model = FinBERT(settings.finbert_revision, settings.finbert_batch_size, settings.finbert_max_tokens)
    started = perf_counter()
    _, loaded, label_mapping, revision = model.load()
    load_seconds = perf_counter() - started
    started = perf_counter()
    predictions = model.predict([(row["dataset_id"], row["headline"]) for row in sample])
    inference_seconds = perf_counter() - started
    records = []
    for row, prediction in zip(sample, predictions, strict=True):
        result = prediction.model_dump(include={"predicted_label", "probability_positive", "probability_negative",
                                                "probability_neutral", "confidence", "sentiment_score"})
        records.append({**row, **result, "correct": row["reference_label"] == prediction.predicted_label})
    reference = [row["reference_label"] for row in records]
    predicted = [row["predicted_label"] for row in records]
    scores = classification_report(reference, predicted, labels=LABELS, output_dict=True, zero_division=0)
    metrics = {
        "dataset": {"name": "SEntFiN 1.0", "revision": REVISION,
                    "paper": "https://arxiv.org/abs/2305.12257", "license": "MIT repository license",
                    **provenance, "original_rows": total, "eligible_unique_headlines": len(eligible),
                    "eligible_distribution": dict(Counter(row["reference_label"] for row in eligible))},
        "phrasebank_overlap": overlap, "sample_size": len(sample), "seed": 42,
        "class_distribution": dict(Counter(reference)), "model": MODEL_NAME, "revision": revision,
        "label_mapping": label_mapping, "device": str(loaded.device), "batch_size": model.batch_size,
        "max_tokens": model.max_tokens, "torch": torch.__version__, "transformers": version("transformers"),
        "sklearn": version("scikit-learn"), "model_load_seconds": load_seconds,
        "inference_seconds": inference_seconds, "accuracy": accuracy_score(reference, predicted),
        "majority_baseline": max(Counter(reference).values()) / len(reference),
        "macro": scores["macro avg"], "labels": LABELS,
        "confusion_matrix": confusion_matrix(reference, predicted, labels=LABELS).tolist(),
        "errors": len(records) - sum(row["correct"] for row in records),
    }
    write_csv(RESULTS / "finbert_predictions.csv", records)
    write_csv(RESULTS / "finbert_classification_report.csv",
              [{"label": label, **scores[label]} for label in [*LABELS, "macro avg", "weighted avg"]])
    write_json(RESULTS / "finbert_metrics.json", metrics)
    print(f"CPU FinBERT accuracy: {metrics['accuracy']:.3f}. Macro F1: {metrics['macro']['f1-score']:.3f}.")


if __name__ == "__main__":
    main()
