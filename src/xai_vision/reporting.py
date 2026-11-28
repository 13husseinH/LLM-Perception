"""Coverage means, signed absolute scales, and inspectable region tables."""

import csv
from io import StringIO

import numpy as np
from PIL import Image, ImageDraw

from xai_vision.contracts import Evaluation
from xai_vision.imaging import Pixels, display


def coverage_map(result: Evaluation, shape: tuple[int, int]) -> Pixels:
    total = np.zeros(shape, dtype=np.float32)
    counts = np.zeros(shape, dtype=np.float32)
    for obs in result.observations:
        b = obs.condition.box
        total[b.y1 : b.y2, b.x1 : b.x2] += obs.metric.value
        counts[b.y1 : b.y2, b.x1 : b.x2] += 1
    return np.divide(total, counts, out=np.zeros_like(total), where=counts > 0)


def heatmap(result: Evaluation, view: Pixels) -> Image.Image:
    values = coverage_map(result, view.shape[:2])
    # Absolute probability scale [-1,1], no per-image autocontrast or smoothing.
    color = np.zeros_like(view)
    color[values >= 0] = [1, 0.28, 0.16]
    color[values < 0] = [0.12, 0.45, 1]
    alpha = (np.abs(values) * 0.85)[:, :, None]
    overlay = display(np.asarray(view * (1 - alpha) + color * alpha, dtype=np.float32))
    width = max(overlay.width, 300)
    canvas = Image.new("RGB", (width, overlay.height + 52), "#101b2c")
    canvas.paste(overlay, ((width - overlay.width) // 2, 0))
    draw = ImageDraw.Draw(canvas)
    for x in range(width - 20):
        v = 2 * x / (width - 21) - 1
        base = np.array([0.12, 0.45, 1]) if v < 0 else np.array([1, 0.28, 0.16])
        rgb = tuple(
            int(c) for c in ((1 - abs(v)) * np.array([235, 235, 235]) + abs(v) * base * 255)
        )
        draw.line((10 + x, overlay.height + 5, 10 + x, overlay.height + 15), fill=rgb)
    draw.text((10, overlay.height + 20), "-1 increase       0       +1 drop", fill="white")
    draw.text((10, overlay.height + 35), "Mean signed region delta; no smoothing", fill="#b8c9df")
    return canvas


def boxes(result: Evaluation, view: Pixels, topk: int = 5) -> Image.Image:
    image = display(view)
    draw = ImageDraw.Draw(image)
    selected = sorted(result.observations, key=lambda o: abs(o.metric.value), reverse=True)[:topk]
    for obs in selected:
        b = obs.condition.box
        color = "#ff4729" if obs.metric.value >= 0 else "#1e73ff"
        draw.rectangle((b.x1, b.y1, b.x2 - 1, b.y2 - 1), outline=color, width=2)
    return image


def region_csv(result: Evaluation) -> str:
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(
        [
            "condition",
            "x1",
            "y1",
            "x2_exclusive",
            "y2_exclusive",
            "intended_pixels",
            "changed_pixels",
            "target",
            "original_probability",
            "perturbed_probability",
            "signed_delta",
            "prediction_flip",
        ]
    )
    for obs in result.observations:
        b, m, c = obs.condition.box, obs.metric, obs.condition
        writer.writerow(
            [
                c.id,
                b.x1,
                b.y1,
                b.x2,
                b.y2,
                c.intended_pixels,
                c.changed_pixels,
                m.target,
                m.original_probability,
                m.perturbed_probability,
                m.value,
                m.prediction_flip,
            ]
        )
    return stream.getvalue()
