"""Shared paths, read-only backups, and measurement output for Phase 7."""

import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import UUID

from backend.app.config import Settings

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/phase6-verification/dashboard.sqlite3"
OUTPUT = ROOT / "data/phase7-evaluation"
DATABASE = OUTPUT / "evaluation.sqlite3"
RESULTS = OUTPUT / "results"
DATASETS = OUTPUT / "datasets"
FIGURES = OUTPUT / "figures"
RUN = UUID("2386bfba-dab9-4b14-8fda-e876f1aa71ad")
REPORT = UUID("67b34978-f110-4122-8e2f-c223506c9306")


def readonly(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def backup(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with closing(readonly(source)) as original, closing(sqlite3.connect(destination)) as copy:
        original.backup(copy)


def evaluation_settings():
    if not DATABASE.exists():
        backup(SOURCE, DATABASE)
    return Settings(database_path=DATABASE)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
