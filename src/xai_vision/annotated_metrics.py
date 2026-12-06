"""Metrics requiring evidence absent from the M3 generative export."""

from collections import Counter
from collections.abc import Iterable

import numpy as np
from numpy.typing import NDArray

from xai_vision.contracts import ClassifierResponse
from xai_vision.metrics import fixed_target_delta
from xai_vision.reliability import FAILURES, RESPONSES, VERSION


def ratio(name: str, total: float, n: int, population: str) -> dict:
    return {
        "id": name,
        "version": VERSION,
        "population": population,
        "numerator": total,
        "denominator": n,
        "value": total / n if n else None,
        "unavailable_reason": None if n else "empty eligible population",
    }


def object_presence(rows: Iterable[tuple[bool | None, str, str]]) -> dict:
    """Reviewed presence label, normalized outcome, and normalized yes/no token."""
    cells: Counter[str] = Counter()
    excluded: Counter[str] = Counter()
    failures: Counter[str] = Counter()
    planned = 0
    for label, outcome, answer in rows:
        planned += 1
        if outcome in FAILURES:
            failures[outcome] += 1
        elif outcome not in RESPONSES:
            raise ValueError("Unrecognized outcome")
        elif label is None:
            excluded["unreviewed"] += 1
        elif outcome != "answer":
            excluded[outcome] += 1
        elif answer not in {"yes", "no"}:
            excluded["nonbinary"] += 1
        else:
            yes = answer == "yes"
            cells[("T" if label == yes else "F") + ("P" if yes else "N")] += 1
    tp, fp, tn, fn = (cells[k] for k in ("TP", "FP", "TN", "FN"))
    valid = cells.total()
    return {
        "planned": planned,
        "excluded_responses": dict(excluded),
        "operational_failures": dict(failures),
        "confusion": {k: cells[k] for k in ("TP", "FP", "TN", "FN")},
        "metrics": [
            ratio("valid_binary_coverage", valid, planned, "all planned presence questions"),
            ratio("precision", tp, tp + fp, "reviewed valid positive predictions"),
            ratio("recall", tp, tp + fn, "reviewed present cases with valid binary answers"),
            ratio("f1", 2 * tp, 2 * tp + fp + fn, "2TP + FP + FN on reviewed valid binary answers"),
            ratio(
                "false_positive_rate",
                fp,
                fp + tn,
                "reviewed absent cases with valid binary answers",
            ),
            ratio("yes_rate", tp + fp, valid, "reviewed valid binary answers"),
        ],
    }


def pointing_accuracy(rows: Iterable[tuple[NDArray, NDArray | None]]) -> dict:
    hits = eligible = 0
    excluded: Counter[str] = Counter()
    for scores, mask in rows:
        if mask is None:
            excluded["missing_mask"] += 1
            continue
        if (
            scores.ndim != 2
            or mask.shape != scores.shape
            or mask.dtype != bool
            or not np.isfinite(scores).all()
        ):
            raise ValueError("Expected aligned finite 2D scores and boolean annotation")
        if not mask.any():
            excluded["empty_mask"] += 1
            continue
        # A nonpositive map makes no positive prediction and counts as a miss.
        hits += int(scores.max() > 0 and mask.flat[scores.argmax()])
        eligible += 1
    return {
        **ratio("pointing_accuracy", hits, eligible, "nonempty reviewed evidence masks"),
        "exclusions": dict(excluded),
    }


def controlled_delta(
    original: ClassifierResponse, relevant: ClassifierResponse, control: ClassifierResponse
) -> dict:
    relevant_drop = fixed_target_delta(original, relevant)
    control_drop = fixed_target_delta(original, control)
    return {
        **ratio(
            "evidence_contrast",
            relevant_drop.value - control_drop.value,
            1,
            "one matched intervention pair on original target",
        ),
        "relevant": relevant_drop.model_dump(),
        "control": control_drop.model_dump(),
    }


def brier_score(
    rows: Iterable[tuple[ClassifierResponse, int | None]], classes: tuple[str, ...]
) -> dict:
    if len(set(classes)) != len(classes) or len(classes) < 2:
        raise ValueError("Expected a distinct ordered class set")
    total = 0.0
    eligible = missing = 0
    for response, label in rows:
        if len(response.probabilities) != len(classes):
            raise ValueError("Class set mismatch")
        if label is None:
            missing += 1
            continue
        if not 0 <= label < len(classes):
            raise ValueError("Label outside fixed class set")
        total += sum((p - (i == label)) ** 2 for i, p in enumerate(response.probabilities))
        eligible += 1
    return {
        **ratio(
            "multiclass_brier",
            total,
            eligible,
            "labeled classifier vectors with fixed ordered class set",
        ),
        "classes": classes,
        "missing_labels": missing,
    }
