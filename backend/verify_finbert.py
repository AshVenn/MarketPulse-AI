"""Reproduce the local FinBERT experiments from the repository root."""

import argparse
import ctypes
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median
from time import perf_counter

from .app.config import Settings
from .app.services.finbert import MODEL_NAME, FinBERT

EXAMPLES = [
    ("Attendu positif", "Microsoft reported stronger than expected quarterly earnings."),
    ("Attendu negatif", "The company announced a significant decline in revenue and operating profit."),
    ("Attendu neutre", "The company will publish its quarterly financial report on Friday."),
]


def copy_database(source: Path, destination: Path) -> None:
    if destination.exists():
        raise FileExistsError(f"Destination already exists: {destination}")
    source_uri = source.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(source_uri, uri=True)) as original:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb"):
            pass
        with closing(sqlite3.connect(destination)) as copied:
            original.backup(copied)
    print(f"Copie SQLite : {destination}")


def windows_working_set() -> tuple[float, float] | None:
    if os.name != "nt":
        return None
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "peak_ws", "ws", "peak_paged_pool", "paged_pool", "peak_nonpaged_pool",
                "nonpaged_pool", "pagefile", "peak_pagefile",
            )
        ]

    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    get_memory = ctypes.WinDLL("psapi").GetProcessMemoryInfo
    get_memory.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    get_memory.restype = wintypes.BOOL
    counters = Counters(size=ctypes.sizeof(Counters))
    if not get_memory(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.size):
        return None
    return counters.ws / 2**20, counters.peak_ws / 2**20


def benchmark(model: FinBERT, load_seconds: float) -> None:
    inputs = [(str(index), EXAMPLES[index % len(EXAMPLES)][1]) for index in range(model.batch_size)]
    model.predict(inputs)
    samples = []
    for _ in range(10):
        start = perf_counter()
        model.predict(inputs[:1])
        samples.append(perf_counter() - start)
    start = perf_counter()
    for _ in range(5):
        model.predict(inputs)
    elapsed = perf_counter() - start
    print(f"Chargement local : {load_seconds:.3f} s")
    print(f"Latence mediane (10 unites, modele chaud) : {median(samples) * 1000:.1f} ms")
    print(f"Debit (5 lots de {len(inputs)}) : {5 * len(inputs) / elapsed:.2f} textes/s")
    memory = windows_working_set()
    if memory is not None:
        print(f"Memoire residente du processus : {memory[0]:.1f} Mio (pic {memory[1]:.1f} Mio)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="mode", required=True)
    for mode in ("model", "synthetic", "benchmark"):
        subcommands.add_parser(mode)
    copy = subcommands.add_parser("copy-database")
    copy.add_argument("source", type=Path)
    copy.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.mode == "copy-database":
        copy_database(args.source, args.destination)
        return

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_PROGRESS_BARS"] = "1"
    settings = Settings()
    service = FinBERT(settings.finbert_revision, settings.finbert_batch_size, settings.finbert_max_tokens)
    start = perf_counter()
    _, model, labels, revision = service.load()
    load_seconds = perf_counter() - start
    print(f"{MODEL_NAME} | {revision} | {next(model.parameters()).device}")
    if args.mode == "model":
        print(f"Architecture : {type(model).__name__} ({model.config.num_hidden_layers} couches)")
        print(f"Parametres : {sum(parameter.numel() for parameter in model.parameters()):,}")
        print(f"Classes : {labels}")
        print(f"Lot : {service.batch_size} | Longueur maximale : {service.max_tokens} jetons | Cache local seul")
    elif args.mode == "synthetic":
        for (expected, text), prediction in zip(EXAMPLES, service.predict(EXAMPLES), strict=True):
            print(f"{expected} | {text}")
            print(f"  {prediction.predicted_label}: P+={prediction.probability_positive:.6f} "
                  f"P-={prediction.probability_negative:.6f} P0={prediction.probability_neutral:.6f} "
                  f"confiance={prediction.confidence:.6f} score={prediction.sentiment_score:+.6f}")
    else:
        benchmark(service, load_seconds)


if __name__ == "__main__":
    main()
