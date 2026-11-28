"""Export only generated-scene runs for the README; never infers or invents results."""

import gzip
import json
from pathlib import Path

from PIL import Image, ImageDraw

from xai_vision.contracts import Evaluation


def main() -> None:
    destination = Path("docs/assets/demo")
    destination.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (960, 370), "#101b2c")
    draw = ImageDraw.Draw(canvas)
    draw.text((20, 16), "ONE SOURCE / TWO TESTED MODELS / FIXED SIGNED SCALE", fill="#63dfc0")
    source = Path("results/classifier-demo/shapes/canonical.png")
    with Image.open(source) as image:
        canvas.paste(image, (48, 68))
    draw.text((20, 43), "Original generated scene (canonical RGB)", fill="white")
    draw.text((20, 308), "Synthetic fixture; no accuracy claim", fill="#bacbde")
    summaries = {}
    for column, name, label in [
        (1, "mock-demo", "Known left-red dependency (mock)"),
        (2, "classifier-demo", "ResNet18 / ImageNet V1 (real)"),
    ]:
        run = Path("results") / name
        raw = (run / "shapes/evaluation.json").read_bytes()
        result = Evaluation.model_validate_json(raw)
        (destination / f"{name}-evaluation.json.gz").write_bytes(gzip.compress(raw, mtime=0))
        (destination / f"{name}-run.json").write_bytes((run / "run.json").read_bytes())
        (destination / f"{name}-regions.csv").write_bytes((run / "shapes/regions.csv").read_bytes())
        with Image.open(run / "shapes/heatmap.png") as overlay:
            canvas.paste(overlay, (320 * column + 10, 68))
        draw.text((320 * column + 10, 43), label, fill="white")
        delta = [o.metric.value for o in result.observations]
        summaries[name] = {
            "class": result.labels[result.target],
            "probability": result.original.probabilities[result.target],
            "min_delta": min(delta),
            "max_delta": max(delta),
            "regions": len(delta),
        }
        draw.text(
            (320 * column + 10, 354),
            f"delta range: {min(delta):+.3f} to {max(delta):+.3f}",
            fill="#bacbde",
        )
    canvas.save(destination / "comparison.png", optimize=True)
    (destination / "summary.json").write_text(json.dumps(summaries, indent=2) + "\n")
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
