import os
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from threading import Lock

from ..sentiment_schemas import SentimentPrediction

MODEL_NAME = "ProsusAI/finbert"
_load_lock = Lock()


class ModelUnavailable(RuntimeError):
    pass


def read_labels(id2label):
    labels = {int(index): label.strip().lower() for index, label in id2label.items()}
    if set(labels) != {0, 1, 2} or set(labels.values()) != {"positive", "negative", "neutral"}:
        raise ValueError("FinBERT must define positive, negative and neutral class labels")
    return labels


def prediction_from_probabilities(
    document_id, probabilities, labels, revision, analyzed_at,
):
    if len(probabilities) != len(labels):
        raise ValueError("FinBERT returned an unexpected number of classes")
    by_label = {labels[index]: probability for index, probability in enumerate(probabilities)}
    winner = max(range(len(probabilities)), key=probabilities.__getitem__)
    # La classe neutre participe à la décision, mais le score compare les deux polarités.
    score = by_label["positive"] - by_label["negative"]
    return SentimentPrediction(
        document_id=document_id, predicted_label=labels[winner],
        probability_positive=by_label["positive"], probability_negative=by_label["negative"],
        probability_neutral=by_label["neutral"], confidence=probabilities[winner],
        sentiment_score=score, model_name=MODEL_NAME,
        model_revision=revision, analyzed_at=analyzed_at,
    )


@cache
def _load_model(revision):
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
    def __init__(self, revision, batch_size, max_tokens):
        self.revision = revision
        self.batch_size = batch_size
        self.max_tokens = max_tokens

    def load(self):
        try:
            with _load_lock:
                return _load_model(self.revision)
        except Exception as exc:
            raise ModelUnavailable(f"Could not load cached {MODEL_NAME} revision {self.revision}. Check local safetensors and dependencies.") from exc

    def predict(self, inputs):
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
                # Softmax transforme les logits en probabilités pour les trois classes.
                logits = model(**encoded).logits
                probabilities = torch.softmax(logits, dim=-1).tolist()
                if len(probabilities) != len(batch):
                    raise ValueError("FinBERT returned an unexpected batch size")
                analyzed_at = datetime.now(UTC)
                for (document_id, _), row in zip(batch, probabilities, strict=True):
                    predictions.append(prediction_from_probabilities(document_id, row, labels, revision, analyzed_at))
        return predictions
