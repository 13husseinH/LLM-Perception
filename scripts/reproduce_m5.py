"""Rebuild M5 exports from read-only SQLite backups and compare all portable files."""

import argparse
import hashlib
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

from xai_vision.benchmark_report import compare, export, read_snapshot
from xai_vision.benchmark_state import journal, records
from xai_vision.generative_contracts import GenerativeResponse
from xai_vision.generative_metrics import normalize

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = ("gemini", "groq")


def reproduce(journals: Path, saved: Path, work: Path) -> None:
    for provider in PROVIDERS:
        original = (journals / f"{provider}.sqlite").resolve().as_uri() + "?mode=ro"
        copy = work / f"{provider}.sqlite"
        with (
            closing(sqlite3.connect(original, uri=True)) as source,
            closing(sqlite3.connect(copy)) as target,
        ):
            source.backup(target)
        with journal(copy) as db:
            for row in records(db):
                if row["state"] == "responded":
                    response = GenerativeResponse.model_validate(row["response"])
                    if (
                        normalize(response, ["yes", "no"]).model_dump(mode="json")
                        != row["normalized"]
                    ):
                        raise ValueError(f"{provider}: parser mismatch for {row['plan']['id']}")
        output = work / provider
        export(copy, output)
        reference = saved / provider
        read_snapshot(reference)
        for name in ("observations.json", "observations.csv", "report.json", "checksums.json"):
            payload = (output / name).read_bytes()
            if payload != (reference / name).read_bytes():
                raise ValueError(f"{provider}/{name} differs from the saved export")
            print(provider, name, hashlib.sha256(payload).hexdigest())
        _, rows = read_snapshot(output)
        print(provider, len(rows), dict(Counter(r["status"] or r["failure"] for r in rows)))
    paired = compare(*(work / provider for provider in PROVIDERS))
    if paired != compare(*(saved / provider for provider in PROVIDERS)):
        raise ValueError("Paired comparison differs")
    for group in paired["paired"]:
        metric = group["first_minus_second"]
        print(
            group["split"],
            group["condition"],
            metric["numerator"],
            metric["denominator"],
            metric["candidates"],
            metric["ci95"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journals", type=Path, default=ROOT / "results/m5-v1")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        reproduce(args.journals, ROOT / "docs/assets/m5", Path(temporary))
