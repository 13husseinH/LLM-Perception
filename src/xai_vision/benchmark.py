"""Frozen local museum benchmark and bounded provider request plans."""

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from xai_vision.contracts import Record
from xai_vision.generative_adapters import validate_image
from xai_vision.storage import safe_child

MANIFEST_SHA256 = "4eacfc151110a37cba2e5c13aa9a93d54bfac68828402e4d4bc0bf257ec12d9b"
# Versioned replacements for the manifest's answer instructions. The question is kept.
# Without a version, the prompt is the manifest's own, as in M5, M7 and M8.
PROMPT_INSTRUCTIONS = {
    "answer-first-1.0": (
        "Begin your reply with one word: yes, no, or unknown. Put any explanation after"
        " that word. If no image is provided, answer unknown. Also answer unknown if the"
        " image does not provide enough information."
    ),
}
Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Fraction = Annotated[float, Field(ge=0, le=1)]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")
    )


class MuseumSample(Record):
    id: str = Field(pattern=r"^[1-9][0-9]{0,9}$")
    accession: str
    object_url: str
    source_url: str
    rights: Literal["CC0"]
    source_sha256: Hash
    view: str
    view_sha256: Hash
    split: Literal["development", "held_out"]
    expected: Literal["yes", "no"]
    box: tuple[Fraction, Fraction, Fraction, Fraction]

    @model_validator(mode="after")
    def consistent(self) -> Self:
        x, y, right, bottom = self.box
        width, height = right - x, bottom - y
        if min(width, height) <= 0 or max(width, height) < 1.25 * min(width, height):
            raise ValueError("Ambiguous or empty evidence box")
        if (height > width) != (self.expected == "yes") or self.view != f"views/{self.id}.png":
            raise ValueError("Inconsistent label or view path")
        return self


class MuseumManifest(Record):
    version: Literal["cma-vessel-1.0"]
    question: str
    instructions: str
    image_free_expected: Literal["unknown"]
    candidate_order_sha256: Hash
    samples: list[MuseumSample] = Field(min_length=50, max_length=50)


def load_benchmark(path: Path) -> tuple[MuseumManifest, dict[str, bytes]]:
    raw = path.read_bytes()
    if digest(raw) != MANIFEST_SHA256:
        raise ValueError("Manifest differs from frozen cma-vessel-1.0")
    manifest = MuseumManifest.model_validate_json(raw)
    order = safe_child(path.parent, "candidate-order.csv").read_bytes()
    if digest(order) != manifest.candidate_order_sha256:
        raise ValueError("Candidate order checksum mismatch")
    selected = [
        r["artwork_id"]
        for r in csv.DictReader(io.StringIO(order.decode()))
        if r["review"] == "selected"
    ]
    ids = [s.id for s in manifest.samples]
    if ids != selected or len(set(ids)) != len(ids):
        raise ValueError("Manifest and selection audit disagree")
    views = {}
    for sample in manifest.samples:
        content = safe_child(path.parent, sample.view).read_bytes()
        if digest(content) != sample.view_sha256:
            raise ValueError(f"View checksum mismatch for {sample.id}")
        validate_image(content)
        views[sample.id] = content
    return manifest, views


def benchmark_prompt(manifest: MuseumManifest, prompt_version: str | None = None) -> str:
    """The manifest question with its own or a versioned set of answer instructions."""
    if prompt_version is None:
        return f"{manifest.question} {manifest.instructions}"
    if prompt_version not in PROMPT_INSTRUCTIONS:
        raise ValueError(f"Unknown prompt version {prompt_version!r}")
    return f"{manifest.question} {PROMPT_INSTRUCTIONS[prompt_version]}"


def request_plan(
    manifest: MuseumManifest, profile: dict, replicate: int, prompt_version: str | None = None
) -> tuple[dict, list[dict]]:
    prompt = benchmark_prompt(manifest, prompt_version)
    protocol: dict = dict(
        dataset=manifest.version,
        manifest_sha256=MANIFEST_SHA256,
        prompt=prompt,
        conditions=["original", "image_free"],
        parser="bounded-token-1.0",
        metric_version="vessel-rates-1.0",
        replicate=replicate,
    )
    if prompt_version is not None:
        # Only versioned prompts add the key, so earlier plans and journals are unchanged.
        protocol["prompt_version"] = prompt_version
    plan = []
    for s in manifest.samples:
        for condition in protocol["conditions"]:
            image_hash = s.view_sha256 if condition == "original" else None
            fingerprint = digest(canonical_json([profile, prompt, image_hash]).encode())
            observation = digest(canonical_json([protocol, s.id, condition, fingerprint]).encode())
            plan.append(
                dict(
                    id=observation,
                    sample_id=s.id,
                    split=s.split,
                    condition=condition,
                    fingerprint=fingerprint,
                    image_sha256=image_hash,
                    expected=s.expected if image_hash else manifest.image_free_expected,
                )
            )
    # Interleave conditions and splits independently of expected labels.
    plan.sort(key=lambda r: digest(f"cma-order-1/{r['sample_id']}/{r['condition']}".encode()))
    return protocol, plan
