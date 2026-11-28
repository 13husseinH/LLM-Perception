"""Pixel-space geometry and seeded fills, independent of inference libraries."""

import hashlib
from io import BytesIO

import numpy as np
from numpy.typing import NDArray
from PIL import Image, ImageOps

from xai_vision.contracts import Box, Perturbation

Pixels = NDArray[np.float32]


def png_bytes(image: Image.Image) -> bytes:
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def canonical(image: Image.Image) -> Image.Image:
    if image.width * image.height > 20_000_000 or max(image.size) > 8192:
        raise ValueError("Image exceeds decoded limits")
    if getattr(image, "n_frames", 1) != 1:
        raise ValueError("Single-frame images required")
    return ImageOps.exif_transpose(image).convert("RGB")


def pixels(image: Image.Image) -> Pixels:
    return np.asarray(image, dtype=np.float32) / np.float32(255)


def display(array: Pixels) -> Image.Image:
    return Image.fromarray(np.rint(array * 255).clip(0, 255).astype(np.uint8))


def pixel_hash(array: Pixels) -> str:
    return hashlib.sha256(np.asarray(array, dtype="<f4").tobytes()).hexdigest()


def regions(width: int, height: int, grid: int) -> list[tuple[str, str, Box]]:
    if not 2 <= grid <= 6 or min(width, height) < grid:
        raise ValueError("Grid must fit model view and be between 2 and 6")
    result: list[tuple[str, str, Box]] = []

    def add(name: str, kind: str, x: int, y: int, w: int, h: int) -> None:
        result.append((name, kind, Box(x1=x, y1=y, x2=x + w, y2=y + h)))

    for row in range(grid):
        for col in range(grid):
            x, y = col * (width // grid), row * (height // grid)
            x2 = width if col == grid - 1 else x + width // grid
            y2 = height if row == grid - 1 else y + height // grid
            add(f"grid-{row}-{col}", "grid", x, y, x2 - x, y2 - y)
    w, h = max(1, width // 4), max(1, height // 4)
    for name, x, y in [
        ("tl", 0, 0),
        ("tr", width - w, 0),
        ("bl", 0, height - h),
        ("br", width - w, height - h),
    ]:
        add(f"corner-{name}", "corner", x, y, w, h)
    w, h = max(1, int(width * 0.18)), max(1, int(height * 0.18))
    for name, x, y, rw, rh in [
        ("top", 0, 0, width, h),
        ("bottom", 0, height - h, width, h),
        ("left", 0, 0, w, height),
        ("right", width - w, 0, w, height),
    ]:
        add(f"border-{name}", "border", x, y, rw, rh)
    w, h = max(1, int(width * 0.45)), max(1, int(height * 0.45))
    add("center", "center", (width - w) // 2, (height - h) // 2, w, h)
    return result


def perturb(array: Pixels, box: Box, config: Perturbation, seed: int) -> Pixels:
    if array.ndim != 3 or array.shape[2] != 3 or not np.isfinite(array).all():
        raise ValueError("Expected finite HWC RGB pixels")
    if array.min() < 0 or array.max() > 1:
        raise ValueError("Pixel values must be in [0,1]")
    if box.x2 > array.shape[1] or box.y2 > array.shape[0]:
        raise ValueError("Box outside model view")
    result = array.copy()
    shape = (box.y2 - box.y1, box.x2 - box.x1, 3)
    mean = array.mean(axis=(0, 1))
    if config.fill == "constant":
        fill = np.full(shape, config.constant, dtype=np.float32)
    elif config.fill == "legacy_zero":
        fill = np.broadcast_to(np.array([0.485, 0.456, 0.406], dtype=np.float32), shape)
    elif config.fill == "mean":
        fill = np.broadcast_to(mean, shape)
    else:
        rng = np.random.Generator(np.random.PCG64(seed))
        fill = np.asarray(
            np.clip(mean + rng.normal(0, config.noise_std, shape), 0, 1), dtype=np.float32
        )
    result[box.y1 : box.y2, box.x1 : box.x2] = fill
    return result
