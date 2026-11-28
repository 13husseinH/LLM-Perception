"""Types for the existing occlusion pipeline, not the future evaluation engine."""

from typing import TypedDict

from torch import Tensor


class MaskedRegion(TypedDict):
    image: Tensor
    bbox: tuple[int, int, int, int]
    mask_type: str
    label: str


class ScoredRegion(TypedDict):
    bbox: tuple[int, int, int, int]
    importance: float
    original_confidence: float
    masked_confidence: float
    mask_type: str
    label: str
    target_class: int
