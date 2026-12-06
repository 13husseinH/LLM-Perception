"""Verify local museum originals and independently reconstruct the frozen model pixels."""

import argparse
import io
from pathlib import Path

from PIL import Image, ImageOps

from xai_vision.benchmark import digest, load_benchmark


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--originals", type=Path, required=True, help="JPEG files named <artwork ID>.jpg"
    )
    parser.add_argument(
        "--manifest", type=Path, default=Path("benchmarks/cma-vessel-v1/manifest.json")
    )
    args = parser.parse_args()
    manifest, views = load_benchmark(args.manifest)
    for sample in manifest.samples:
        raw = (args.originals / f"{sample.id}.jpg").read_bytes()
        if digest(raw) != sample.source_sha256:
            raise ValueError(f"Original checksum mismatch for {sample.id}")
        with Image.open(io.BytesIO(raw), formats=["JPEG"]) as original:
            image = ImageOps.exif_transpose(original).convert("RGB")
        scaled = ImageOps.contain(image, (256, 256), Image.Resampling.LANCZOS)
        expected = Image.new("RGB", (256, 256), "white")
        expected.paste(scaled, ((256 - scaled.width) // 2, (256 - scaled.height) // 2))
        with Image.open(io.BytesIO(views[sample.id]), formats=["PNG"]) as view:
            if expected.tobytes() != view.tobytes():
                raise ValueError(f"Transformed pixels differ for {sample.id}")
    print(f"Verified {len(views)} source hashes, model-view hashes and reconstructed pixel arrays")


if __name__ == "__main__":
    main()
