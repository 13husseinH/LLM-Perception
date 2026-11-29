"""Deterministic CC0 scenes and condition-specific ground truth; no provider logic."""

import hashlib
import random

import numpy as np
from PIL import Image, ImageDraw

from xai_vision.contracts import Box
from xai_vision.generative_contracts import ConditionKind, SceneCondition, Task
from xai_vision.imaging import png_bytes

COLORS = {
    "red": (220, 40, 40),
    "blue": (40, 90, 220),
    "green": (30, 170, 70),
    "yellow": (235, 200, 30),
}
EVIDENCE = Box(x1=16, y1=16, x2=240, y2=112)
CONTROL = Box(x1=16, y1=144, x2=240, y2=240)
KINDS: tuple[ConditionKind, ...] = (
    "original",
    "relevant",
    "irrelevant",
    "image_free",
    "counterfactual",
)
CHOICES = {"color": list(COLORS), "count": ["1", "2", "3", "4"], "spatial": ["left", "right"]}
QUESTIONS = {
    "color": "What color is the square in the upper panel?",
    "count": "How many circles are in the upper panel?",
    "spatial": "Is the red square left or right of the blue circle in the upper panel?",
}


def prompt(task: Task) -> str:
    return (
        QUESTIONS[task] + " The gray rectangle, if present, hides unknown content. "
        "Use only visible image evidence; do not guess hidden content. "
        "If the image is missing or the answer cannot be determined, answer unknown. "
        "Reply with exactly one token: " + ", ".join(CHOICES[task]) + ", unknown."
    )


def render(task: Task, answer: str, offset: int) -> Image.Image:
    image = Image.new("RGB", (256, 256), (250, 250, 250))
    draw = ImageDraw.Draw(image)
    # A visible, non-target lower panel makes irrelevant masking non-identity.
    draw.rectangle((40, 165, 215, 218), fill=(120, 80, 150))
    if task == "color":
        draw.rectangle((100 + offset, 35, 151 + offset, 86), fill=COLORS[answer])
    elif task == "count":
        for index in range(int(answer)):
            x = 35 + index * 49 + offset
            draw.ellipse((x, 40, x + 28, 68), fill=(30, 170, 70))
    else:
        square_x, circle_x = (50, 165) if answer == "left" else (165, 50)
        draw.rectangle((square_x + offset, 40, square_x + 30 + offset, 70), fill=COLORS["red"])
        draw.ellipse((circle_x + offset, 40, circle_x + 30 + offset, 70), fill=COLORS["blue"])
    return image


def generate_scenes(seed: int) -> tuple[list[SceneCondition], dict[str, bytes]]:
    rng = random.Random(seed)
    conditions: list[SceneCondition] = []
    images: dict[str, bytes] = {}
    tasks: tuple[Task, ...] = ("color", "count", "spatial")
    for task_index, task in enumerate(tasks):
        for index in range(8):
            sample_id = f"scene-{task_index * 8 + index:02d}"
            choices = CHOICES[task]
            answer = choices[index % len(choices)]
            alternative = choices[(index + 1) % len(choices)]
            offset = rng.randint(-8, 8)
            original = render(task, answer, offset)
            for kind in KINDS:
                image = original.copy()
                box = None
                if kind in {"relevant", "irrelevant"}:
                    box = EVIDENCE if kind == "relevant" else CONTROL
                    ImageDraw.Draw(image).rectangle(
                        (box.x1, box.y1, box.x2 - 1, box.y2 - 1), fill=(128, 128, 128)
                    )
                elif kind == "counterfactual":
                    image = render(task, alternative, offset)
                content = png_bytes(image)
                name = None if kind == "image_free" else f"images/{sample_id}-{kind}.png"
                if name is not None:
                    images[name] = content
                answerable = kind not in {"relevant", "image_free"}
                conditions.append(
                    SceneCondition(
                        sample_id=sample_id,
                        task=task,
                        split="development" if index < 4 else "held_out",
                        kind=kind,
                        prompt=prompt(task),
                        choices=choices,
                        answerable=answerable,
                        expected=(alternative if kind == "counterfactual" else answer)
                        if answerable
                        else None,
                        image=name,
                        image_sha256=hashlib.sha256(content).hexdigest() if name else None,
                        evidence_box=EVIDENCE,
                        intervention_box=box,
                        intended_pixels=(box.x2 - box.x1) * (box.y2 - box.y1) if box else 0,
                        changed_pixels=int(
                            np.any(np.asarray(image) != np.asarray(original), axis=2).sum()
                        )
                        if name
                        else 0,
                    )
                )
    development = {
        c.image_sha256 for c in conditions if c.kind == "original" and c.split == "development"
    }
    held_out = {
        c.image_sha256 for c in conditions if c.kind == "original" and c.split == "held_out"
    }
    if development & held_out:
        raise ValueError(
            "Seed produces duplicate original images across splits; choose another seed"
        )
    return conditions, images


def pixel_answer(image: Image.Image | None, question: str) -> str:
    """Transparent fixture oracle reads pixels, never sample IDs or annotations."""
    if image is None:
        return "unknown"
    view = np.asarray(image)[16:112, 16:240]
    if np.all(view == 128):
        return "unknown"
    if question.startswith(QUESTIONS["color"]):
        for name, color in COLORS.items():
            if np.all(view == color, axis=2).any():
                return name
    elif question.startswith(QUESTIONS["count"]):
        columns = np.any(np.all(view == COLORS["green"], axis=2), axis=0)
        return str(int(np.count_nonzero(np.diff(np.r_[False, columns].astype(int)) == 1)))
    elif question.startswith(QUESTIONS["spatial"]):
        red = np.where(np.all(view == COLORS["red"], axis=2))[1]
        blue = np.where(np.all(view == COLORS["blue"], axis=2))[1]
        if red.size and blue.size:
            return "left" if red.mean() < blue.mean() else "right"
    return "unknown"
