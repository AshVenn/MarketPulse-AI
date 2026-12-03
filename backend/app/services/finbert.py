import os
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from threading import Lock
from typing import Any

from ..sentiment_schemas import SentimentPrediction

MODEL_NAME = "ProsusAI/finbert"
_load_lock = Lock()


class ModelUnavailable(RuntimeError):
    pass


def read_labels(id2label: dict) -> dict[int, str]:
    labels = {int(index): label.strip().lower() for index, label in id2label.items()}
    if set(labels) != {0, 1, 2} or set(labels.values()) != {"positive", "negative", "neutral"}:
        raise ValueError("FinBERT must define positive, negative and neutral class labels")
    return labels


def prediction_from_probabilities(
    document_id: str, probabilities: list[float], labels: dict[int, str], revision: str, analyzed_at: datetime,
) -> SentimentPrediction:
    if len(probabilities) != len(labels):
        raise ValueError("FinBERT returned an unexpected number of classes")
    by_label = {labels[index]: probability for index, probability in enumerate(probabilities)}
    winner = max(range(len(probabilities)), key=probabilities.__getitem__)
    return SentimentPrediction(
        document_id=document_id, predicted_label=labels[winner],
        probability_positive=by_label["positive"], probability_negative=by_label["negative"],
        probability_neutral=by_label["neutral"], confidence=probabilities[winner],
        sentiment_score=by_label["positive"] - by_label["negative"], model_name=MODEL_NAME,
        model_revision=revision, analyzed_at=analyzed_at,
    )


@cache
def _load_model(revision: str) -> tuple[Any, Any, dict[int, str], str]:
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    snapshot = Path(snapshot_download(MODEL_NAME, revision=revision, local_files_only=True))
    if snapshot.name != revision:
        raise ValueError("The cached model does not match the requested revision")
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False)
    model = AutoModelForSequenceClassification.from_pretrained(
        snapshot, local_files_only=True, trust_remote_code=False, use_safetensors=True,
    ).to("cpu")
    model.eval()
    return tokenizer, model, read_labels(model.config.id2label), snapshot.name


class FinBERT:
    def __init__(self, revision: str, batch_size: int, max_tokens: int) -> None:
        self.revision = revision
        self.batch_size = batch_size
        self.max_tokens = max_tokens

    def load(self) -> tuple[Any, Any, dict[int, str], str]:
        try:
            with _load_lock:
                return _load_model(self.revision)
        except Exception as exc:
            raise ModelUnavailable(f"Could not load cached {MODEL_NAME} revision {self.revision}. Check local safetensors and dependencies.") from exc

    def predict(self, inputs: list[tuple[str, str]]) -> list[SentimentPrediction]:
        if not inputs:
            return []
        tokenizer, model, labels, revision = self.load()
        import torch

        predictions = []
        with torch.inference_mode():
            for start in range(0, len(inputs), self.batch_size):
                batch = inputs[start:start + self.batch_size]
                encoded = tokenizer([text for _, text in batch], padding=True, truncation=True,
                                    max_length=self.max_tokens, return_tensors="pt")
                probabilities = torch.softmax(model(**encoded).logits, dim=-1).tolist()
                if len(probabilities) != len(batch):
                    raise ValueError("FinBERT returned an unexpected batch size")
                analyzed_at = datetime.now(UTC)
                predictions.extend(prediction_from_probabilities(document_id, row, labels, revision, analyzed_at)
                                   for (document_id, _), row in zip(batch, probabilities, strict=True))
        return predictions
