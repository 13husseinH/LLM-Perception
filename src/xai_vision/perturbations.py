"""Versioned pixel interventions on explicit binary masks in canonical coordinates."""

from typing import Literal

import numpy as np
from numpy.typing import NDArray
from PIL import Image, ImageFilter
from pydantic import Field

from xai_vision.contracts import Box, Record
from xai_vision.imaging import Pixels, display, pixels

Mask = NDArray[np.bool_]


class Intervention(Record):
    version: Literal["1.0"] = "1.0"
    kind: Literal["constant", "blur", "noise"] = "constant"
    constant: float = Field(default=128 / 255, ge=0, le=1)
    radius: float = Field(default=8, gt=0, le=32)
    noise_std: float = Field(default=0.15, gt=0, le=0.5)
    seed: int = Field(default=0, ge=0, le=2**32 - 1)


def validate_mask(mask: Mask, shape: tuple[int, int]) -> None:
    if mask.dtype != np.bool_ or mask.ndim != 2 or mask.shape != shape or not mask.any():
        raise ValueError("Expected nonempty binary mask matching image dimensions")


def region_mask(width: int, height: int, boxes: list[Box]) -> Mask:
    if min(width, height) < 1 or width * height > 20_000_000 or max(width, height) > 8192:
        raise ValueError("Unsupported mask dimensions")
    mask = np.zeros((height, width), dtype=np.bool_)
    for box in boxes:
        if box.x2 > width or box.y2 > height:
            raise ValueError("Region outside canonical image; implicit clipping is forbidden")
        mask[box.y1 : box.y2, box.x1 : box.x2] = True
    validate_mask(mask, (height, width))
    return mask


def segmentation_mask(image: Image.Image, size: tuple[int, int]) -> Mask:
    """Accept exact binary annotation PNGs; never interpolate or threshold labels."""
    if image.size != size or image.mode not in {"1", "L"}:
        raise ValueError("Segmentation must be binary and already in canonical coordinates")
    values = np.asarray(image.convert("L"))
    if not np.isin(values, [0, 255]).all():
        raise ValueError("Segmentation contains nonbinary values")
    mask = values == 255
    validate_mask(mask, (size[1], size[0]))
    return mask


def matched_control(support: Mask, forbidden: Mask, seed: int) -> Mask:
    """Uniform seeded choice among all unclipped translations with zero forbidden overlap."""
    validate_mask(support, support.shape)
    if forbidden.dtype != np.bool_ or forbidden.shape != support.shape:
        raise ValueError("Forbidden mask must match support")
    if support.size > 256 * 256:
        raise ValueError("Exact control search is bounded to 65536 pixels")
    ys, xs = np.nonzero(support)
    tile = support[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    h, w = tile.shape
    candidates = []
    for y in range(support.shape[0] - h + 1):
        for x in range(support.shape[1] - w + 1):
            if not np.any(tile & forbidden[y : y + h, x : x + w]):
                candidates.append((y, x))
    if not candidates:
        raise ValueError("Impossible matched control: no equal-shape nonoverlapping translation")
    rng = np.random.Generator(np.random.PCG64(seed))
    y, x = candidates[int(rng.integers(len(candidates)))]
    control = np.zeros_like(support)
    control[y : y + h, x : x + w] = tile
    return control


def apply_intervention(array: Pixels, support: Mask, spec: Intervention) -> tuple[Pixels, Mask]:
    if array.ndim != 3 or array.shape[2] != 3 or not np.isfinite(array).all():
        raise ValueError("Expected finite HWC RGB pixels")
    if array.min() < 0 or array.max() > 1:
        raise ValueError("Pixels must be in [0,1]")
    validate_mask(support, array.shape[:2])
    result = array.copy()
    if spec.kind == "constant":
        result[support] = spec.constant
    elif spec.kind == "blur":
        # Filter the complete source, then composite only inside the supplied mask.
        blurred = pixels(display(array).filter(ImageFilter.GaussianBlur(spec.radius)))
        result[support] = blurred[support]
    else:
        rng = np.random.Generator(np.random.PCG64(spec.seed))
        result[support] = np.clip(
            array[support] + rng.normal(0, spec.noise_std, (int(support.sum()), 3)), 0, 1
        )
    return result, np.any(result != array, axis=2)
