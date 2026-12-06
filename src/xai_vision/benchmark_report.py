"""Portable, deterministic M5 exports without raw provider envelopes."""

import csv
import io
import json
import shutil
from collections import Counter
from pathlib import Path
from uuid import uuid4

from xai_vision.benchmark import canonical_json, digest
from xai_vision.benchmark_state import get_meta, journal, snapshot
from xai_vision.reliability import DRAWS, SEED, estimate
from xai_vision.storage import atomic_write, json_bytes, safe_child


def success(row: dict) -> int | None:
    if row["state"] != "responded":
        return None
    if row["condition"] == "image_free":
        return int(row["status"] == "abstention")
    return int(row["answer"] == row["expected"])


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
            coverage = estimate(
                "coverage", ((r["sample_id"], int(r["state"] == "responded")) for r in subset)
            )
            measured = estimate(
                "accuracy" if condition == "original" else "abstention_recall",
                ((r["sample_id"], success(r)) for r in subset),
            )
            groups.append(
                dict(
                    split=split,
                    condition=condition,
                    planned=len(subset),
                    responses=coverage["numerator"],
                    coverage=coverage["value"],
                    correct=measured["numerator"],
                    observed_success=measured["value"],
                    end_to_end_success=measured["numerator"] / len(subset),
                    metrics=[coverage, measured],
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
        bootstrap=dict(
            unit="source artwork ID",
            draws=DRAWS,
            seed=SEED,
            method="PCG64 percentile 95%, linear quantiles",
        ),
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
    # Create a sibling with the destination parent's inherited permissions. On
    # Windows a private temp parent would carry its owner-only ACL into the export.
    staging = output.parent / f".m5-export-{uuid4().hex}"
    staging.mkdir()
    try:
        for k, v in files.items():
            atomic_write(staging / k, v)
        staging.rename(output)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return report


def read_snapshot(path: Path) -> tuple[dict, list[dict]]:
    """Read a checksummed portable snapshot without opening an execution journal."""

    def read(name: str, limit: int) -> bytes:
        with safe_child(path, name).open("rb") as stream:
            value = stream.read(limit + 1)
        if len(value) > limit:
            raise ValueError("Snapshot exceeds size limit")
        return value

    checksums = json.loads(read("checksums.json", 4096))
    if not isinstance(checksums, dict) or set(checksums) != {
        "report.json",
        "observations.json",
        "observations.csv",
    }:
        raise ValueError("Unexpected export files")
    content = {name: read(name, 2 * 1024 * 1024) for name in checksums}
    if any(digest(raw) != checksums[name] for name, raw in content.items()):
        raise ValueError("Export checksum mismatch")
    bundle = json.loads(content["observations.json"])
    if not isinstance(bundle, dict) or bundle.get("version") != "1.0":
        raise ValueError("Unknown observation export version")
    return json.loads(content["report.json"]), bundle["observations"]


def compare(first: Path, second: Path) -> dict:
    return compare_snapshots(read_snapshot(first), read_snapshot(second))


def compare_snapshots(first: tuple[dict, list[dict]], second: tuple[dict, list[dict]]) -> dict:
    reports = []
    observations = []
    for report, rows in (first, second):
        cases = {
            (r["sample_id"], r["split"], r["condition"], r["expected"], r["image_sha256"]): success(
                r
            )
            for r in rows
        }
        if len(cases) != 100 or len(rows) != 100:
            raise ValueError("Incomplete or duplicated comparison cases")
        observations.append(cases)
        if (
            report["export_version"] != "museum-report-1.0"
            or report["progress"]["status"] != "finished"
        ):
            raise ValueError("Comparison requires finished compatible exports")
        reports.append(report)
    if reports[0]["run"]["settings"]["protocol"] != reports[1]["run"]["settings"]["protocol"]:
        left_protocol, right_protocol = (r["run"]["settings"]["protocol"] for r in reports)
        differences = sorted(
            k
            for k in left_protocol.keys() | right_protocol
            if left_protocol.get(k) != right_protocol.get(k)
        )
        raise ValueError("Incompatible protocol fields: " + ", ".join(differences))
    profiles = [r["run"]["settings"]["profile"] for r in reports]
    if any(profiles[0].get(k) != profiles[1].get(k) for k in ("settings", "image_policy")):
        raise ValueError("Incompatible requested generation or image settings")
    left, right = observations
    if left.keys() != right.keys():
        raise ValueError("Comparison case identities, input image hashes or labels differ")
    paired = []
    for split in ("development", "held_out"):
        for condition in ("original", "image_free"):
            contributions = []
            for key in left:
                if key[1:3] == (split, condition):
                    a, b = left[key], right[key]
                    contributions.append((key[0], None if a is None or b is None else a - b))
            paired.append(
                dict(
                    split=split,
                    condition=condition,
                    first_minus_second=estimate("provider_success_difference", contributions),
                )
            )
    return dict(
        configurations=[
            dict(profile=r["run"]["settings"]["profile"], groups=r["groups"]) for r in reports
        ],
        paired=paired,
    )
