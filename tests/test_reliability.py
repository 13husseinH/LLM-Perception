import csv
from dataclasses import replace
from itertools import product
from pathlib import Path

import numpy as np
import pytest

from xai_vision.annotated_metrics import (
    brier_score,
    controlled_delta,
    object_presence,
    pointing_accuracy,
)
from xai_vision.contracts import ClassifierResponse
from xai_vision.reliability import Response, controls, estimate, summarize
from xai_vision.reliability_report import read_export, report

EXPORT = Path(__file__).resolve().parents[1] / "docs/assets/m3/observations.csv"


def test_all_small_binary_confusions():
    for tp, fp, tn, fn in product(range(3), repeat=4):
        counts = [tp, fp, tn, fn]
        planned = sum(counts)
        rows = [
            row
            for row, count in zip(
                [
                    (True, "answer", "yes"),
                    (False, "answer", "yes"),
                    (False, "answer", "no"),
                    (True, "answer", "no"),
                ],
                counts,
                strict=True,
            )
            for _ in range(count)
        ]
        results = object_presence(rows)
        assert list(results["confusion"].values()) == counts
        fractions = [
            (planned, planned),
            (tp, tp + fp),
            (tp, tp + fn),
            (2 * tp, 2 * tp + fp + fn),
            (fp, fp + tn),
            (tp + fp, planned),
        ]
        for m, (n, d) in zip(results["metrics"], fractions, strict=True):
            assert (m["numerator"], m["denominator"]) == (n, d)
            assert m["value"] == (n / d if d else None)


def test_presence_exclusions():
    result = object_presence(
        [
            (None, "answer", "no"),
            (False, "abstention", ""),
            (True, "timeout", ""),
            (True, "answer", "blue"),
        ]
    )
    assert result["excluded_responses"] == {"unreviewed": 1, "abstention": 1, "nonbinary": 1}
    assert result["operational_failures"] == {"timeout": 1}
    assert result["metrics"][0]["denominator"] == 4


@pytest.mark.parametrize(
    "outcome,accuracy,recall,coverage",
    [
        ("answer", 0.5, 0, 1),
        ("abstention", 0, 1, 1),
        ("refusal", 0, 0, 1),
        ("truncated", 0, 0, 1),
        ("invalid", 0, 0, 1),
        ("empty", 0, 0, 1),
        ("timeout", None, None, 0),
    ],
)
def test_pathological_models(outcome, accuracy, recall, coverage):
    # Image-ignoring model receives both colors and an unanswerable/uncertain scene.
    base = Response(
        "a", "hash", "original", 0, "retained", "red", outcome, "red" if outcome == "answer" else ""
    )
    rows = [
        base,
        replace(base, expected="blue"),
        replace(base, state="removed", expected=""),
        replace(base, state="uncertain", expected=""),
    ]
    result = summarize(rows)
    rates = result["metrics"]
    assert rates["accuracy"]["value"] == accuracy
    assert rates["abstention_recall"]["value"] == recall
    assert rates["coverage"]["value"] == coverage
    assert (
        sum(result["response_counts"].values()) + sum(result["operational_failures"].values()) == 4
    )
    assert rates["end_to_end_success"]["denominator"] == 3
    assert rates["invalid_output"]["numerator"] == (
        4 if outcome in {"truncated", "invalid", "empty"} else 0
    )
    assert summarize([])["metrics"]["accuracy"]["unavailable_reason"]


def test_conditional_selection_and_failures():
    rows = []
    for i, (original, control) in enumerate(
        [("wrong", "wrong"), ("red", "wrong"), ("red", "red"), ("timeout", "red")]
    ):
        base = Response(str(i), str(i), "original", 0, "retained", "red", "answer", original)
        if original == "timeout":
            base = replace(base, outcome="timeout", answer="")
        rows.append(base)
        for suffix in ("", "_large"):
            rows.extend(
                [
                    replace(
                        base, condition="irrelevant" + suffix, answer=control, outcome="answer"
                    ),
                    replace(
                        base,
                        condition="relevant" + suffix,
                        outcome="abstention",
                        answer="",
                        state="removed",
                        expected="",
                    ),
                ]
            )
    metrics = controls(rows)["irrelevant"]
    assert metrics["consistency"]["contrast"]["value"] == 2 / 3
    assert metrics["perturbed_accuracy"]["contrast"]["value"] == 1 / 3
    assert metrics["accuracy_given_correct"]["contrast"]["value"] == 1 / 2
    assert metrics["accuracy_given_correct"]["pair_coverage"]["value"] == 2 / 4
    assert metrics["consistency_given_correct"]["contrast"]["value"] == 1 / 2
    assert metrics["abstention_difference"]["contrast"]["value"] == 1


def test_cluster_bootstrap_does_not_gain_precision_from_copies():
    contributions = [(str(i), int(i % 2 == 0)) for i in range(8)]
    single = estimate("coverage", contributions)
    repeated = estimate("coverage", contributions * 25)
    assert repeated["eligible_images"] == 8
    assert repeated["ci95"] == single["ci95"] == [0.125, 0.875]
    assert estimate("coverage", [("a", 1), ("a", 0)])["ci95"] is None


@pytest.mark.parametrize("dependency", [0, 1])
def test_faithfulness_against_alternative_intervention(dependency):
    # Fit a region ranking by zeroing each pixel. Independently test it with a
    # held-out replacement intensity on a new scene for left/right dependencies.

    def predict(pixels):
        p = 0.5 + 0.45 * pixels[dependency]
        return ClassifierResponse(logits=[0, 0], probabilities=[p, 1 - p])

    def change(scene, region, value):
        perturbed = scene.copy()
        perturbed[region] = value
        return predict(perturbed)

    train = np.array([0.8, 0.9])
    ranked = int(
        np.argmax(
            [predict(train).probabilities[0] - change(train, i, 0).probabilities[0] for i in (0, 1)]
        )
    )
    assert ranked == dependency
    held = np.array([0.6, 0.7])
    contrast = controlled_delta(
        predict(held), change(held, ranked, 0.2), change(held, 1 - ranked, 0.2)
    )
    assert contrast["value"] == pytest.approx(0.45 * (held[dependency] - 0.2))
    assert controlled_delta(predict(held), change(held, ranked, 1), predict(held))["value"] < 0


def test_pointing_and_calibration():
    scores = np.array([[1.0, 1.0]])
    mask = np.array([[True, False]])
    result = pointing_accuracy(
        [(scores, mask), (-scores, mask), (scores, None), (scores, np.zeros_like(mask))]
    )
    assert (result["numerator"], result["denominator"]) == (1, 2)
    assert result["exclusions"] == {"missing_mask": 1, "empty_mask": 1}
    with pytest.raises(ValueError):
        pointing_accuracy([(scores, mask.T)])
    p = ClassifierResponse(logits=[0, 0], probabilities=[0.75, 0.25])
    assert brier_score([(p, 0), (p, None)], ("red", "blue"))["value"] == 0.125
    with pytest.raises(ValueError):
        brier_score([(p, 3)], ("red", "blue"))


def test_published_export_recomputation():
    result = report(EXPORT)
    assert (
        result["input_sha256"] == "6544532a38b3154d42763415c96cf37fefe731a97f9b0eed211cfda120664ff4"
    )
    # Independently count matched rows directly from the source CSV.
    with EXPORT.open() as stream:
        by_provider = {
            (r["provider"], r["sample_id"], r["condition"]): r
            for r in csv.DictReader(stream)
            if r["replicate"] == "0"
        }
    eligible = [
        (a, by_provider["groq", s, c])
        for (p, s, c), a in by_provider.items()
        if p == "gemini"
        and a["evidence_status"] != "uncertain"
        and a["outcome"] != "timeout"
        and by_provider["groq", s, c]["outcome"] != "rate_limit"
    ]

    def success(r):
        return r["answer"] == r["expected"] if r["expected"] else r["outcome"] == "abstention"

    paired = result["primary_provider_contrasts"][0]["contrast"]
    assert paired["denominator"] == len(eligible) == 41
    assert paired["numerator"] == sum(int(success(a)) - int(success(b)) for a, b in eligible) == -12
    for provider, total, repeats, agreement in [("groq", 61, 15, 7), ("gemini", 119, 30, 30)]:
        data = result["providers"][provider]
        assert data["primary"]["metrics"]["coverage"]["numerator"] == total
        assert data["repetitions"]["metrics"]["coverage"]["numerator"] == repeats
        assert data["repeat_agreement"]["contrast"]["denominator"] == agreement
    assert (
        result["providers"]["groq"]["primary_pairs"]["irrelevant"]["consistency"]["contrast"][
            "denominator"
        ]
        == 2
    )


def test_reject_corrupt_exports():
    lines = EXPORT.read_bytes().splitlines(keepends=True)
    for invalid in [
        lines[:-1],
        lines + [lines[1]],
        [b"bad\n"],
        [lines[0], lines[1].replace(b",answer,", b",unknown_status,")],
    ]:
        with pytest.raises(ValueError):
            read_export(b"".join(invalid))
