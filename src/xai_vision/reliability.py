"""Versioned M4 estimators over normalized evidence. No inference or provider access."""

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import get_args

import numpy as np

from xai_vision.generative_contracts import NormalizedAnswer, RequestFailure

RESPONSES = frozenset(get_args(NormalizedAnswer.model_fields["status"].annotation))
FAILURES = frozenset(get_args(RequestFailure.model_fields["code"].annotation))
VERSION = "2.0"
DRAWS = 2000
SEED = 20261204

# Entries describe the denominator. Each candidate contributes once, or is excluded.
POPULATIONS = {
    "coverage": "all planned requests",
    "accuracy": "observed answerable requests",
    "false_abstention": "observed answerable requests",
    "abstention_recall": "observed unanswerable requests",
    "unsupported_answer": "observed unanswerable requests",
    "abstention_precision": "observed abstentions with known answerability",
    "invalid_output": "all observed responses (invalid, empty or truncated in numerator)",
    "success": "observed requests with known answerability",
    "end_to_end_success": "planned requests with known answerability",
    "pair_coverage": "all candidate pairs",
    "consistency": "pairs with two substantive answers",
    "consistency_given_correct": "pairs with a correct original and a substantive control answer",
    "perturbed_accuracy": "pairs with two responses and answerable perturbed condition",
    "accuracy_given_correct": "observed perturbed responses with a correct original answer",
    "abstention_difference": "matched relevant/control pairs with two observed responses",
    "provider_success_difference": "matched provider pairs with known labels and two responses",
    "repeat_agreement": "primary/repeat pairs with two valid answers or epistemic abstentions",
}


def estimate(metric: str, contributions: Iterable[tuple[str, int | None]]) -> dict:
    """Ratio of sums. A draw repeats all contributions from each selected source image."""
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    candidates = 0
    for image, score in contributions:
        candidates += 1
        group = totals[image]
        if score is not None:
            group[0] += score
            group[1] += 1
    numerator = sum(g[0] for g in totals.values())
    denominator = sum(g[1] for g in totals.values())
    clusters = sum(g[1] > 0 for g in totals.values())
    interval = None
    used = 0
    if clusters >= 2:
        data = np.array([totals[key] for key in sorted(totals)])
        rng = np.random.Generator(np.random.PCG64(SEED))
        # Bound temporary storage independently of the number of bootstrap draws.
        ratios = []
        for _ in range(DRAWS // 50):
            indices = rng.integers(len(data), size=(50, len(data)))
            sums = data[indices].sum(axis=1)
            valid = sums[sums[:, 1] > 0]
            ratios.extend(valid[:, 0] / valid[:, 1])
        used = len(ratios)
        interval = np.quantile(ratios, [0.025, 0.975], method="linear").tolist()
    return {
        "id": metric,
        "version": VERSION,
        "population": POPULATIONS[metric],
        "numerator": numerator,
        "denominator": denominator,
        "candidates": candidates,
        "excluded": candidates - denominator,
        "eligible_images": clusters,
        "value": numerator / denominator if denominator else None,
        "unavailable_reason": None if denominator else "empty eligible population",
        "ci95": interval,
        "ci_unavailable_reason": None if interval else "fewer than two eligible source images",
        "nonempty_draws": used,
    }


@dataclass(frozen=True)
class Response:
    sample: str
    image: str  # source image, including for image-free controls
    condition: str
    replicate: int
    state: str
    expected: str
    outcome: str
    answer: str

    @property
    def observed(self) -> bool:
        return self.outcome in RESPONSES

    @property
    def correct(self) -> bool:
        return self.outcome == "answer" and self.answer == self.expected

    @property
    def success(self) -> bool:
        return self.correct if self.expected else self.outcome == "abstention"


def summarize(rows: list[Response]) -> dict:
    def measure(
        name: str, eligible: Callable[[Response], bool], score: Callable[[Response], bool]
    ) -> dict:
        return estimate(name, ((r.image, int(score(r)) if eligible(r) else None) for r in rows))

    def answerable(r: Response) -> bool:
        return r.observed and bool(r.expected)

    def unanswerable(r: Response) -> bool:
        return r.observed and r.state == "removed"

    def abstained(r: Response) -> bool:
        return r.outcome == "abstention"

    return {
        "planned": len(rows),
        "response_counts": dict(Counter(r.outcome for r in rows if r.observed)),
        "operational_failures": dict(Counter(r.outcome for r in rows if not r.observed)),
        "uncertain_annotations": sum(r.state == "uncertain" for r in rows),
        "metrics": {
            "coverage": measure("coverage", lambda r: True, lambda r: r.observed),
            "accuracy": measure("accuracy", answerable, lambda r: r.correct),
            "false_abstention": measure("false_abstention", answerable, abstained),
            "abstention_recall": measure("abstention_recall", unanswerable, abstained),
            "unsupported_answer": measure(
                "unsupported_answer", unanswerable, lambda r: r.outcome == "answer"
            ),
            "abstention_precision": measure(
                "abstention_precision",
                lambda r: abstained(r) and r.state != "uncertain",
                unanswerable,
            ),
            "invalid_output": measure(
                "invalid_output",
                lambda r: r.observed,
                lambda r: r.outcome in {"invalid", "empty", "truncated"},
            ),
            "success": measure(
                "success", lambda r: r.observed and r.state != "uncertain", lambda r: r.success
            ),
            "end_to_end_success": measure(
                "end_to_end_success", lambda r: r.state != "uncertain", lambda r: r.success
            ),
        },
    }


type Pairs = list[tuple[Response, Response]]


def paired(metric: str, pairs: Pairs, score: Callable[[Response, Response], int | None]) -> dict:
    scores = [(a.image, score(a, b)) for a, b in pairs]
    exclusions: Counter[str] = Counter()
    for (a, b), (_, value) in zip(pairs, scores, strict=True):
        if value is not None:
            continue
        if not (a.observed and b.observed):
            exclusions["operational_failure_on_either_side"] += 1
        elif metric == "provider_success_difference":
            exclusions["uncertain_annotation"] += 1
        elif metric in {"accuracy_given_correct", "consistency_given_correct"} and not a.correct:
            exclusions["original_not_correct"] += 1
        else:
            exclusions["ineligible_response_status"] += 1
    return {
        "exclusions": dict(exclusions),
        "contrast": estimate(metric, scores),
        "pair_coverage": estimate(
            "pair_coverage", ((image, int(s is not None)) for image, s in scores)
        ),
    }


def controls(rows: list[Response]) -> dict:
    index = {(r.sample, r.replicate, r.condition): r for r in rows}
    result = {}
    for size in ("", "_large"):
        controls = [r for r in rows if r.condition == "irrelevant" + size]
        original = [(index[r.sample, r.replicate, "original"], r) for r in controls]
        matched = [(index[r.sample, r.replicate, "relevant" + size], r) for r in controls]
        result["irrelevant" + size] = {
            "consistency": paired(
                "consistency",
                original,
                lambda a, b: a.answer == b.answer if a.outcome == b.outcome == "answer" else None,
            ),
            "perturbed_accuracy": paired(
                "perturbed_accuracy",
                original,
                lambda a, b: b.correct if a.observed and b.observed else None,
            ),
            "consistency_given_correct": paired(
                "consistency_given_correct",
                original,
                lambda a, b: a.answer == b.answer if a.correct and b.outcome == "answer" else None,
            ),
            "accuracy_given_correct": paired(
                "accuracy_given_correct",
                original,
                lambda a, b: b.correct if a.correct and b.observed else None,
            ),
            "abstention_difference": paired(
                "abstention_difference",
                matched,
                lambda a, b: (
                    int(a.outcome == "abstention") - int(b.outcome == "abstention")
                    if a.observed and b.observed
                    else None
                ),
            ),
        }
    return result
