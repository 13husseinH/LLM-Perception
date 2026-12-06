"""Portable, deterministic M5 exports without raw provider envelopes."""

import csv
import io
import json
import tempfile
from collections import Counter
from pathlib import Path

from xai_vision.benchmark import canonical_json, digest
from xai_vision.benchmark_state import get_meta, journal, snapshot
from xai_vision.storage import atomic_write, json_bytes


def export(database: Path, output: Path) -> dict:
    if not database.is_file():
        raise ValueError("Benchmark database does not exist")
    with journal(database) as db:
        meta, rows = snapshot(db)
        progress = get_meta(db, "progress")
    observations = []
    for row in sorted(rows, key=lambda r: r["plan"]["id"]):
        response = row.get("response", {})
        normalized = row.get("normalized", {})
        observations.append(
            dict(
                **row["plan"],
                state=row["state"],
                attempt_id=row.get("attempt_id"),
                started_at=row.get("started_at"),
                finished_at=row.get("finished_at"),
                returned_model=response.get("returned_model"),
                usage=response.get("usage"),
                raw_sha256=digest(canonical_json(response["raw"]).encode()) if response else None,
                status=normalized.get("status"),
                answer=normalized.get("answer"),
                failure=row.get("failure", {}).get("code"),
                retry_after_seconds=row.get("retry_after_seconds"),
            )
        )
    groups = []
    for split in ("development", "held_out"):
        for condition in ("original", "image_free"):
            subset = [
                r for r in observations if r["split"] == split and r["condition"] == condition
            ]
            observed = [r for r in subset if r["state"] == "responded"]
            correct = sum(
                r["answer"] == r["expected"]
                if condition == "original"
                else r["status"] == "abstention"
                for r in observed
            )
            groups.append(
                dict(
                    split=split,
                    condition=condition,
                    planned=len(subset),
                    responses=len(observed),
                    coverage=len(observed) / len(subset),
                    correct=correct,
                    observed_success=correct / len(observed) if observed else None,
                    end_to_end_success=correct / len(subset),
                    outcomes=dict(
                        Counter(r["status"] or r["failure"] or r["state"] for r in subset)
                    ),
                )
            )
    report = dict(
        export_version="museum-report-1.0",
        run=meta,
        progress=progress,
        groups=groups,
        actual_cost_usd=None,
        limitations="One response per case. Selected clear museum silhouettes. Identical image-free prompts. Quota failures can change the observed population.",
    )
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(observations[0]), lineterminator="\n")
    writer.writeheader()
    for row in observations:
        writer.writerow(
            {k: canonical_json(v) if isinstance(v, dict) else v for k, v in row.items()}
        )
    files = {
        "observations.csv": stream.getvalue().encode(),
        "observations.json": json_bytes({"version": "1.0", "observations": observations}),
        "report.json": json_bytes(report),
    }
    files["checksums.json"] = json_bytes({k: digest(v) for k, v in files.items()})
    if output.exists():
        if (
            not output.is_dir()
            or set(p.name for p in output.iterdir()) != set(files)
            or any((output / k).read_bytes() != v for k, v in files.items())
        ):
            raise ValueError("Export destination contains a different snapshot")
        return report
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staging = Path(tmp) / "snapshot"
        for k, v in files.items():
            atomic_write(staging / k, v)
        staging.rename(output)
    return report


def compare(first: Path, second: Path) -> list[dict]:
    reports = []
    for path in (first, second):
        raw = (path / "report.json").read_bytes()
        if digest(raw) != json.loads((path / "checksums.json").read_bytes())["report.json"]:
            raise ValueError("Report checksum mismatch")
        report = json.loads(raw)
        if (
            report["export_version"] != "museum-report-1.0"
            or report["progress"]["status"] != "finished"
        ):
            raise ValueError("Comparison requires finished compatible exports")
        reports.append(report)
    if reports[0]["run"]["settings"]["protocol"] != reports[1]["run"]["settings"]["protocol"]:
        raise ValueError("Incompatible dataset, prompt, conditions, metrics or replicate")
    return [dict(profile=r["run"]["settings"]["profile"], groups=r["groups"]) for r in reports]
