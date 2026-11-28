"""One bounded, sequential classifier engine for API and CLI."""

import hashlib
from collections.abc import Callable
from time import perf_counter

import numpy as np
from PIL import Image

from xai_vision.adapters import Classifier
from xai_vision.contracts import (
    ClassifierResponse,
    Condition,
    Evaluation,
    EvaluationConfig,
    Observation,
)
from xai_vision.imaging import Pixels, canonical, perturb, pixel_hash, png_bytes, regions
from xai_vision.metrics import fixed_target_delta


def evaluate(
    image: Image.Image,
    adapter: Classifier,
    config: EvaluationConfig,
    on_condition: Callable[[Observation, Pixels], None] | None = None,
    on_original: Callable[[ClassifierResponse, Pixels], None] | None = None,
) -> tuple[Evaluation, Pixels]:
    source = canonical(image)
    view, preparation = adapter.prepare(source)
    plan = regions(view.shape[1], view.shape[0], config.perturbation.grid_size)
    if "classifier_probabilities" not in adapter.describe().get("capabilities", []):
        raise ValueError("Adapter does not expose classifier probabilities")
    if config.perturbation.fill == "legacy_zero" and preparation.get("mean") != [
        0.485,
        0.456,
        0.406,
    ]:
        raise ValueError("legacy_zero requires documented ImageNet normalization")
    start = perf_counter()
    original = adapter.infer(view)
    elapsed = perf_counter() - start
    if len(adapter.labels) != len(original.probabilities):
        raise ValueError("Label mapping does not match response")
    if on_original is not None:
        on_original(original, view)
    observations = []
    for index, (name, kind, box) in enumerate(plan):
        seed = (config.perturbation.seed + index) % 2**32
        changed = perturb(view, box, config.perturbation, seed)
        start = perf_counter()
        answer = adapter.infer(changed)
        latency = perf_counter() - start
        condition = Condition(
            id=name,
            kind=kind,
            box=box,
            seed=seed,
            intended_pixels=(box.x2 - box.x1) * (box.y2 - box.y1),
            changed_pixels=int(np.any(changed != view, axis=2).sum()),
            image_sha256=pixel_hash(changed),
        )
        observation = Observation(
            condition=condition,
            response=answer,
            metric=fixed_target_delta(original, answer),
            latency_seconds=latency,
        )
        if on_condition is not None:
            on_condition(observation, changed)
        observations.append(observation)
    result = Evaluation(
        config=config,
        model_metadata=adapter.describe(),
        image_metadata={
            "canonical_size": list(source.size),
            "canonical_sha256": hashlib.sha256(png_bytes(source)).hexdigest(),
            "orientation": "EXIF transposed",
            "color": "RGB; alpha discarded; no ICC conversion",
            "view_sha256": pixel_hash(view),
            "pixel_encoding": "HWC little-endian float32 RGB [0,1]",
            "preprocessing": preparation,
        },
        labels=adapter.labels,
        target=original.predicted_class,
        original=original,
        original_latency_seconds=elapsed,
        observations=observations,
    )
    return result, view
