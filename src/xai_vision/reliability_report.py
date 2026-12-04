"""Offline analysis of the published controlled-evidence-1.0 observation export."""

import csv
import hashlib
import io
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from xai_vision.reliability import (
    DRAWS,
    FAILURES,
    RESPONSES,
    SEED,
    VERSION,
    Response,
    controls,
    paired,
    summarize,
)
from xai_vision.scenes import CHOICES

STATES = {
    "original": "retained",
    "irrelevant": "retained",
    "irrelevant_large": "retained",
    "counterfactual": "altered",
    "image_free": "removed",
    "relevant": "removed",
    "relevant_large": "removed",
    "blur": "uncertain",
    "segmentation": "uncertain",
    "noise": "uncertain",
}
COLUMNS = "provider sample_id condition replicate image_sha256 intended_pixels evidence_status expected outcome answer source_observation_sha256".split()


def read_export(content: bytes) -> dict[str, list[Response]]:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    if reader.fieldnames != COLUMNS:
        raise ValueError("Expected M3 controlled observation CSV header")
    records = list(reader)
    originals = {}
    seen = set()
    labels: dict[tuple[str, str], tuple[str, str, int]] = {}
    plans: dict[tuple[str, str, int], set[str]] = defaultdict(set)
    for r in records:
        if None in r or None in r.values():
            raise ValueError("Malformed M3 CSV row")
        provider, sample, kind = r["provider"], r["sample_id"], r["condition"]
        rep = int(r["replicate"])
        key = provider, sample, rep, kind
        if not provider or not sample or key in seen or rep < 0:
            raise ValueError("Invalid or duplicate observation identity")
        seen.add(key)
        plans[provider, sample, rep].add(kind)
        state = r["evidence_status"]
        if (
            kind not in STATES
            or STATES[kind] != state
            or bool(r["expected"]) != (state in {"retained", "altered"})
        ):
            raise ValueError("Invalid M3 annotation")
        image = r["image_sha256"]
        pattern = "" if kind == "image_free" else "[0-9a-f]{64}"
        if not re.fullmatch(pattern, image):
            raise ValueError("Invalid supplied image hash")
        if not re.fullmatch("[0-9a-f]{64}", r["source_observation_sha256"]):
            raise ValueError("Invalid observation hash")
        annotation = (image, r["expected"], int(r["intended_pixels"]))
        if not 0 <= annotation[2] <= 256**2:
            raise ValueError("Invalid intervention area")
        if labels.setdefault((sample, kind), annotation) != annotation:
            raise ValueError("Incompatible images or annotations across paired requests")
        if kind == "original":
            originals[sample] = image
        if r["outcome"] not in RESPONSES | FAILURES or bool(r["answer"]) != (
            r["outcome"] == "answer"
        ):
            raise ValueError("Unrecognized outcome or inconsistent normalized answer")
    if any(kinds != STATES.keys() or (p, s, 0) not in plans for (p, s, _), kinds in plans.items()):
        raise ValueError("Incomplete condition block or missing primary block")
    for sample in originals:
        expected = labels[sample, "original"][1]
        if any(labels[sample, k][1] != expected for k in ("irrelevant", "irrelevant_large")):
            raise ValueError("Control label differs from original")
        if labels[sample, "counterfactual"][1] == expected:
            raise ValueError("Counterfactual label unchanged")
    providers: dict[str, list[Response]] = defaultdict(list)
    task_choices = {value: choices for choices in CHOICES.values() for value in choices}
    for r in records:
        choices = task_choices.get(labels[r["sample_id"], "original"][1], [])
        if not choices or any(
            token and token not in choices for token in (r["expected"], r["answer"])
        ):
            raise ValueError("Expected label or normalized answer outside source task choices")
        providers[r["provider"]].append(
            Response(
                r["sample_id"],
                originals[r["sample_id"]],
                r["condition"],
                int(r["replicate"]),
                r["evidence_status"],
                r["expected"],
                r["outcome"],
                r["answer"],
            )
        )
    return providers


def report(path: Path) -> dict:
    content = path.read_bytes()
    providers = read_export(content)
    summaries = {}
    primary = {}
    for provider, rows in sorted(providers.items()):
        first = [r for r in rows if r.replicate == 0]
        repeats = [r for r in rows if r.replicate > 0]
        primary[provider] = {(r.sample, r.condition): r for r in first}
        repeat_pairs = [(primary[provider][r.sample, r.condition], r) for r in repeats]
        summaries[provider] = {
            "primary": summarize(first),
            "repetitions": summarize(repeats),
            "conditions": {k: summarize([r for r in first if r.condition == k]) for k in STATES},
            "primary_pairs": controls(first),
            "repeat_pairs": controls(repeats),
            "repeat_agreement": paired(
                "repeat_agreement",
                repeat_pairs,
                lambda a, b: (
                    (a.outcome, a.answer) == (b.outcome, b.answer)
                    if a.outcome in {"answer", "abstention"}
                    and b.outcome in {"answer", "abstention"}
                    else None
                ),
            ),
        }
    comparisons = []
    for left, right in combinations(primary, 2):
        a, b = primary[left], primary[right]
        if a.keys() != b.keys():
            raise ValueError("Provider plans differ")
        comparisons.append(
            {
                "left": left,
                "right": right,
                **paired(
                    "provider_success_difference",
                    [(a[k], b[k]) for k in sorted(a)],
                    lambda x, y: (
                        int(x.success) - int(y.success)
                        if x.state != "uncertain" and x.observed and y.observed
                        else None
                    ),
                ),
            }
        )
    return {
        "schema_version": VERSION,
        "protocol": "controlled-evidence-1.0",
        "input_sha256": hashlib.sha256(content).hexdigest(),
        "bootstrap": {
            "unit": "original image SHA-256",
            "draws": DRAWS,
            "seed": SEED,
            "method": "PCG64 percentile, linear quantiles, omit zero denominators",
        },
        "providers": summaries,
        "primary_provider_contrasts": comparisons,
    }
