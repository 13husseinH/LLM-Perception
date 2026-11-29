"""Explicit reviewed documentation projection of a completed synthetic run.

Raw wire JSON stays local. Exported text, metrics and source hashes remain auditable.
This command does not publish, transmit, or perform inference.
"""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw

from xai_vision.generative_contracts import GenerativeObservation, SceneCondition
from xai_vision.generative_metrics import summarize
from xai_vision.multimodal import recompute
from xai_vision.scenes import KINDS
from xai_vision.storage import atomic_write, json_bytes


def export(source: Path, output: Path) -> None:
    metrics = recompute(source)
    manifest = json.loads((source / "run.json").read_bytes())
    if manifest["status"] not in {"completed", "completed_with_errors"}:
        raise ValueError("Only finished runs can be exported; operational failures stay visible")
    conditions = [
        SceneCondition.model_validate(c)
        for c in json.loads((source / "dataset.json").read_bytes())["conditions"]
    ]
    observations = [
        GenerativeObservation.model_validate_json(p.read_bytes())
        for p in sorted((source / "observations").glob("*.json"))
    ]
    selected = {(o.sample_id, o.condition) for o in observations}
    conditions = [c for c in conditions if (c.sample_id, c.kind) in selected]
    exported = []
    for observation in observations:
        record = observation.model_dump(mode="json")
        if record["response"]:
            record["response"]["raw"] = {
                "omitted": "Raw API envelope retained locally; text, finish, model and usage preserved"
            }
        exported.append(record)
    # Recompute from the projection to ensure no scientific outcome was altered.
    assert (
        summarize(conditions, [GenerativeObservation.model_validate(o) for o in exported])
        == metrics
    )
    evidence = {
        "schema_version": "1.0",
        "export_policy": "synthetic-evidence-docs-1.0",
        "omissions": ["raw API envelopes", "provider response IDs", "unused scene annotations"],
        "source_run_sha256": hashlib.sha256((source / "run.json").read_bytes()).hexdigest(),
        "source_observation_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((source / "observations").glob("*.json"))
        },
        "run": manifest,
        "conditions": [c.model_dump(mode="json") for c in conditions],
        "observations": exported,
        "metrics": metrics,
    }
    output.mkdir(parents=True, exist_ok=False)
    atomic_write(output / "evidence.json", json_bytes(evidence))
    strip = Image.new("RGB", (1000, 250), (245, 248, 252))
    draw = ImageDraw.Draw(strip)
    labels = {
        "original": "Original",
        "relevant": "Relevant removed",
        "irrelevant": "Matched irrelevant",
        "image_free": "No image",
        "counterfactual": "Counterfactual",
    }
    for index, kind in enumerate(KINDS):
        c = next(c for c in conditions if c.sample_id == "scene-00" and c.kind == kind)
        x = index * 200
        if c.image:
            with Image.open(source / c.image) as image:
                strip.paste(image.resize((192, 192)), (x + 4, 28))
        else:
            draw.rectangle((x + 4, 28, x + 195, 219), fill=(225, 231, 240))
            draw.text((x + 55, 110), "Text only", fill=(30, 45, 65))
        draw.text((x + 8, 8), labels[kind], fill=(30, 45, 65))
        observation = next(
            o
            for o in observations
            if o.sample_id == c.sample_id and o.condition == kind and o.replicate == 0
        )
        text = observation.response.text.strip() if observation.response else "failure"
        draw.text(
            (x + 8, 228),
            f"Expected: {c.expected or 'unknown'} | Got: {text[:20]}",
            fill=(30, 45, 65),
        )
    strip.save(output / "conditions.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export(args.run, args.output)
