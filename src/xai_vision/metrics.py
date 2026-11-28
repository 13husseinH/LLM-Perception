"""Pure fixed-target metric; no inference or visualization dependencies."""

from xai_vision.contracts import ClassifierResponse, Metric


def fixed_target_delta(original: ClassifierResponse, changed: ClassifierResponse) -> Metric:
    if len(original.probabilities) != len(changed.probabilities):
        raise ValueError("Class set changed between conditions")
    target = original.predicted_class
    before, after = original.probabilities[target], changed.probabilities[target]
    return Metric(
        target=target,
        value=before - after,
        original_probability=before,
        perturbed_probability=after,
        prediction_flip=target != changed.predicted_class,
    )
