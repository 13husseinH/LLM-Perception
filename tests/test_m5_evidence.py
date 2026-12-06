"""Independently reconcile the published real observations without loading a provider."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("provider", ["gemini", "groq"])
def test_published_museum_pilot(provider):
    folder = ROOT / "docs/assets/m5" / provider
    for name, checksum in json.loads((folder / "checksums.json").read_bytes()).items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == checksum
    manifest = (ROOT / "benchmarks/cma-vessel-v1/manifest.json").read_bytes()
    samples = {s["id"]: s for s in json.loads(manifest)["samples"]}
    report = json.loads((folder / "report.json").read_bytes())
    settings = report["run"]["settings"]
    assert settings["protocol"]["manifest_sha256"] == hashlib.sha256(manifest).hexdigest()
    assert settings["max_spend_usd"] == 0 and settings["free_tier_confirmed"] is True
    assert settings["max_attempts"] == settings["concurrency"] == 1
    assert settings["profile"]["provider"] == provider
    assert report["progress"]["status"] == "finished"
    rows = json.loads((folder / "observations.json").read_bytes())["observations"]
    assert len(rows) == settings["max_requests"] == 100
    assert len({r["id"] for r in rows}) == len({r["attempt_id"] for r in rows}) == 100
    assert {(r["sample_id"], r["condition"]) for r in rows} == {
        (key, condition) for key in samples for condition in ("original", "image_free")
    }
    with (folder / "observations.csv").open(newline="", encoding="utf-8") as stream:
        flat = {r["id"]: r for r in csv.DictReader(stream)}
    for row in rows:
        sample = samples[row["sample_id"]]
        original = row["condition"] == "original"
        assert row["split"] == sample["split"]
        assert row["expected"] == (sample["expected"] if original else "unknown")
        assert row["image_sha256"] == (sample["view_sha256"] if original else None)
        assert row["state"] in {"responded", "failed", "uncertain"}
        assert bool(row["raw_sha256"]) == bool(row["status"]) == (row["state"] == "responded")
        assert bool(row["failure"]) == (row["state"] != "responded")
        assert row["finished_at"] >= row["started_at"]
        for field in (
            "state",
            "condition",
            "expected",
            "attempt_id",
            "status",
            "answer",
            "failure",
            "raw_sha256",
        ):
            assert flat[row["id"]][field] == (row[field] or "")
    for group in report["groups"]:
        subset = [
            r for r in rows if (r["split"], r["condition"]) == (group["split"], group["condition"])
        ]
        responses = [r for r in subset if r["state"] == "responded"]
        correct = sum(
            (r["answer"] == r["expected"])
            or (r["expected"] == "unknown" and r["status"] == "abstention")
            for r in responses
        )
        assert (len(subset), len(responses), correct) == (
            group["planned"],
            group["responses"],
            group["correct"],
        )
        assert group["outcomes"] == dict(Counter(r["status"] or r["failure"] for r in subset))
