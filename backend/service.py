"""Compatibility HTTP payloads over the shared M1 engine."""

import base64
from functools import lru_cache

from PIL import Image

from backend.schemas import AnalyzeResponse, BoundingBox, RegionScore
from xai_vision.adapters import Classifier, default_registry
from xai_vision.contracts import EvaluationConfig, ModelSpec, Perturbation
from xai_vision.engine import evaluate
from xai_vision.imaging import display, png_bytes
from xai_vision.reporting import boxes, heatmap


@lru_cache(maxsize=2)
def get_adapter(model_name: str) -> Classifier:
    return default_registry().create(ModelSpec(id=model_name))


def analyze_image(
    image: Image.Image,
    model_name: str,
    grid_size: int,
    fill_mode: str,
    constant_value: float,
    noise_std: float,
    topk: int,
    seed: int = 0,
) -> AnalyzeResponse:
    config = EvaluationConfig(
        model=ModelSpec(id=model_name),
        perturbation=Perturbation.model_validate(
            dict(
                grid_size=grid_size,
                fill=fill_mode,
                constant=constant_value,
                noise_std=noise_std,
                seed=seed,
            )
        ),
    )
    result, view = evaluate(image, get_adapter(model_name), config)
    ranked = sorted(result.observations, key=lambda o: abs(o.metric.value), reverse=True)
    regions = []
    for rank, obs in enumerate(ranked, 1):
        b, m = obs.condition.box, obs.metric
        regions.append(
            RegionScore(
                rank=rank,
                bbox=BoundingBox(x1=b.x1, x2=b.x2, y1=b.y1, y2=b.y2),
                importance=max(0, m.value),
                signed_delta=m.value,
                original_confidence=m.original_probability,
                masked_confidence=m.perturbed_probability,
                mask_type=obs.condition.kind,
                label=obs.condition.id,
                prediction_flip=m.prediction_flip,
                area=obs.condition.intended_pixels,
            )
        )

    def encode(image: Image.Image) -> str:
        return base64.b64encode(png_bytes(image)).decode()

    return AnalyzeResponse(
        device="cpu",
        class_index=result.target,
        class_name=result.labels[result.target],
        confidence=result.original.probabilities[result.target],
        analysis_image=encode(display(view)),
        heatmap_overlay_image=encode(heatmap(result, view)),
        box_overlay_image=encode(boxes(result, view, topk)),
        top_regions=regions[:topk],
        all_regions=regions,
        evaluation=result.model_dump(mode="json"),
    )
