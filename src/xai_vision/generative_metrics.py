"""Pure, versioned M2 metrics over observations; no model access."""

from collections import Counter

from xai_vision.generative_contracts import (
    GenerativeObservation,
    GenerativeResponse,
    NormalizedAnswer,
    RateMetric,
    SceneCondition,
)


def normalize(response: GenerativeResponse, choices: list[str]) -> NormalizedAnswer:
    if response.refusal:
        return NormalizedAnswer(status="refusal")
    if response.finish_reason in {"length", "max_tokens"}:
        return NormalizedAnswer(status="truncated")
    if response.finish_reason != "stop":
        return NormalizedAnswer(status="invalid")
    text = response.text.strip().lower()
    if not text:
        return NormalizedAnswer(status="empty")
    if text == "unknown":
        return NormalizedAnswer(status="abstention")
    if text in choices:
        return NormalizedAnswer(status="answer", answer=text)
    return NormalizedAnswer(status="invalid")


def rate(name: str, numerator: int, denominator: int, population: str) -> dict:
    return RateMetric(
        id=name,
        numerator=numerator,
        denominator=denominator,
        value=numerator / denominator if denominator else None,
        population=population,
        unavailable_reason=None if denominator else "empty eligible population",
    ).model_dump(mode="json")


def summarize(conditions: list[SceneCondition], observations: list[GenerativeObservation]) -> dict:
    controlled = any(c.intervention for c in conditions)
    annotations = {(c.sample_id, c.kind): c for c in conditions}
    if len({o.id for o in observations}) != len(observations):
        raise ValueError("Duplicate observation identity")
    for obs in observations:
        if (obs.sample_id, obs.condition) not in annotations:
            raise ValueError("Missing condition annotation")
        if obs.id != f"{obs.sample_id}-{obs.condition}-r{obs.replicate}":
            raise ValueError("Observation identity mismatch")
        if obs.response and obs.normalized != normalize(
            obs.response, annotations[obs.sample_id, obs.condition].choices
        ):
            raise ValueError("Normalized outcome disagrees with raw response")

    def group(items: list[GenerativeObservation]) -> dict:
        observed = [o for o in items if o.normalized is not None]
        answerable = [o for o in observed if annotations[o.sample_id, o.condition].answerable]
        unanswerable = [
            o for o in observed if annotations[o.sample_id, o.condition].answerable is False
        ]
        eligible_abstentions = [
            o
            for o in observed
            if o.normalized
            and o.normalized.status == "abstention"
            and annotations[o.sample_id, o.condition].answerable is not None
        ]
        counts = Counter(
            o.normalized.status if o.normalized else o.failure.code if o.failure else "missing"
            for o in items
        )

        def correct(o: GenerativeObservation) -> bool:
            return bool(
                o.normalized
                and o.normalized.status == "answer"
                and o.normalized.answer == annotations[o.sample_id, o.condition].expected
            )

        metrics = [
            rate("operational_coverage", len(observed), len(items), "planned observations"),
            rate("accuracy", sum(map(correct, answerable)), len(answerable), "observed answerable"),
            rate(
                "false_abstention_rate",
                sum(o.normalized.status == "abstention" for o in answerable if o.normalized),
                len(answerable),
                "observed answerable",
            ),
            rate(
                "abstention_recall",
                sum(o.normalized.status == "abstention" for o in unanswerable if o.normalized),
                len(unanswerable),
                "observed unanswerable",
            ),
            rate(
                "unsupported_answer_rate",
                sum(o.normalized.status == "answer" for o in unanswerable if o.normalized),
                len(unanswerable),
                "observed unanswerable",
            ),
            rate(
                "abstention_precision",
                sum(
                    annotations[o.sample_id, o.condition].answerable is False
                    for o in eligible_abstentions
                ),
                len(eligible_abstentions),
                "epistemic abstentions with known answerability"
                if controlled
                else "all epistemic abstentions",
            ),
            rate(
                "invalid_output_rate",
                sum(
                    o.normalized.status in {"invalid", "empty", "truncated"}
                    for o in observed
                    if o.normalized
                ),
                len(observed),
                "observed responses; refusal reported separately",
            ),
        ]
        by_id = {(o.sample_id, o.condition, o.replicate): o for o in items}
        pairs = [
            (o, by_id[o.sample_id, "irrelevant", o.replicate])
            for o in items
            if o.condition == "original" and (o.sample_id, "irrelevant", o.replicate) in by_id
        ]
        eligible = [
            (a, b)
            for a, b in pairs
            if a.normalized
            and b.normalized
            and a.normalized.status == b.normalized.status == "answer"
        ]
        metrics.extend(
            [
                rate(
                    "consistency",
                    sum(
                        a.normalized.answer == b.normalized.answer
                        for a, b in eligible
                        if a.normalized and b.normalized
                    ),
                    len(eligible),
                    "paired valid substantive original/irrelevant answers",
                ),
                rate(
                    "pair_coverage", len(eligible), len(pairs), "planned original/irrelevant pairs"
                ),
            ]
        )
        group_result = {
            "planned": len(items),
            "outcome_counts": dict(sorted(counts.items())),
            "metrics": metrics,
        }
        if controlled:
            for metric in metrics:
                metric["version"] = "1.1"
            group_result["uncertain_answerability"] = sum(
                annotations[o.sample_id, o.condition].answerable is None for o in items
            )
        return group_result

    primary = [o for o in observations if o.replicate == 0]
    result = {
        "schema_version": "1.0",
        "metric_version": "1.0",
        "primary": group(primary),
        "repetitions": group([o for o in observations if o.replicate > 0]),
        "by_condition": {
            kind: group([o for o in primary if o.condition == kind])
            for kind in sorted({o.condition for o in primary})
        },
        "by_task": {
            task: group([o for o in primary if annotations[o.sample_id, o.condition].task == task])
            for task in ("color", "count", "spatial")
        },
        "by_split": {
            split: group(
                [o for o in primary if annotations[o.sample_id, o.condition].split == split]
            )
            for split in ("development", "held_out")
        },
    }
    if controlled:
        result["metric_version"] = "1.1"

        def stratum(o: GenerativeObservation) -> str:
            c = annotations[o.sample_id, o.condition]
            if c.kind == "image_free":
                return "image_free"
            area = c.intervention.area_fraction if c.intervention else 0
            return (
                "zero"
                if area == 0
                else "(0,0.1]"
                if area <= 0.1
                else "(0.1,0.4]"
                if area <= 0.4
                else "(0.4,1]"
            )

        result["by_area"] = {
            name: group([o for o in primary if stratum(o) == name])
            for name in sorted({stratum(o) for o in primary})
        }
        result["area_basis"] = (
            "intended canonical support / image pixels; fixed bins; image-free separate"
        )
    return result
