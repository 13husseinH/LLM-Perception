"""Atomic versioned artifacts; no pickle, database, cache or resume in M1."""

import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import numpy as np
from PIL import Image

from xai_vision.adapters import Registry, default_registry
from xai_vision.contracts import (
    ClassifierResponse,
    Dataset,
    EvaluationConfig,
    Observation,
    RunConfig,
    RunManifest,
)
from xai_vision.engine import evaluate
from xai_vision.imaging import Pixels, canonical, display, png_bytes
from xai_vision.reporting import boxes, heatmap, region_csv


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: str | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = stream.name
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def safe_child(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root.resolve()) or Path(relative).is_absolute():
        raise ValueError("Dataset paths must remain inside manifest directory")
    return candidate


def code_identity(directory: Path) -> dict:
    package_hash = hashlib.sha256()
    for source in sorted(Path(__file__).parent.glob("*.py")):
        package_hash.update(source.name.encode())
        package_hash.update(source.read_bytes())
    identity = {"source_sha256": package_hash.hexdigest()}
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=directory, stderr=subprocess.DEVNULL, text=True
        ).strip()
        dirty = bool(
            subprocess.check_output(
                ["git", "status", "--porcelain"],
                cwd=directory,
                stderr=subprocess.DEVNULL,
                text=True,
            )
        )
        return {**identity, "commit": commit, "dirty": dirty}
    except (OSError, subprocess.CalledProcessError):
        return {**identity, "commit": None, "dirty": None}


def run(config_file: Path, registry: Registry | None = None) -> Path:
    config_file = config_file.resolve()
    config = RunConfig.model_validate_json(config_file.read_bytes())
    dataset_path = (config_file.parent / config.dataset).resolve()
    raw = dataset_path.read_bytes()
    dataset = Dataset.model_validate_json(raw)
    # Verify every source before loading weights or starting inference.
    for sample in dataset.samples:
        source = safe_child(dataset_path.parent, sample.image)
        if source.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("Image exceeds byte limit")
        if hashlib.sha256(source.read_bytes()).hexdigest() != sample.sha256:
            raise ValueError(f"Image checksum mismatch: {sample.id}")
    output = (config_file.parent / config.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = datetime.now(UTC).isoformat()
    completed: list[str] = []
    adapter = None
    error = None
    try:
        adapter = (registry or default_registry()).create(config.model)
        atomic_write(output / "dataset.json", raw)
        atomic_write(output / "config.json", json_bytes(config.model_dump(mode="json")))
        for sample in dataset.samples:
            folder = output / sample.id
            folder.mkdir()
            with Image.open(
                safe_child(dataset_path.parent, sample.image), formats=["PNG", "JPEG"]
            ) as opened:
                image = canonical(opened)
            atomic_write(folder / "canonical.png", png_bytes(image))

            def persist(obs: Observation, changed: Pixels, folder: Path = folder) -> None:
                name = obs.condition.id
                atomic_write(
                    folder / "conditions" / f"{name}.json", json_bytes(obs.model_dump(mode="json"))
                )
                # Exact float pixels for replay; PNG is a rounded inspection copy.
                atomic_write(
                    folder / "conditions" / f"{name}.f32",
                    np.asarray(changed, dtype="<f4").tobytes(),
                )
                atomic_write(folder / "conditions" / f"{name}.png", png_bytes(display(changed)))
                support = np.zeros(changed.shape[:2], dtype=np.uint8)
                b = obs.condition.box
                support[b.y1 : b.y2, b.x1 : b.x2] = 255
                atomic_write(
                    folder / "conditions" / f"{name}-support.png",
                    png_bytes(Image.fromarray(support)),
                )

            def persist_original(
                answer: ClassifierResponse, view: Pixels, folder: Path = folder
            ) -> None:
                atomic_write(
                    folder / "original.json", answer.model_dump_json(indent=2).encode() + b"\n"
                )
                atomic_write(folder / "view.f32", np.asarray(view, dtype="<f4").tobytes())

            evaluation_config = EvaluationConfig(
                model=config.model, perturbation=config.perturbation
            )
            result, view = evaluate(image, adapter, evaluation_config, persist, persist_original)
            atomic_write(folder / "view.png", png_bytes(display(view)))
            atomic_write(folder / "view.f32", np.asarray(view, dtype="<f4").tobytes())
            atomic_write(
                folder / "evaluation.json", result.model_dump_json(indent=2).encode() + b"\n"
            )
            atomic_write(
                folder / "observations.jsonl",
                b"".join(o.model_dump_json().encode() + b"\n" for o in result.observations),
            )
            atomic_write(folder / "heatmap.png", png_bytes(heatmap(result, view)))
            atomic_write(folder / "boxes.png", png_bytes(boxes(result, view)))
            atomic_write(folder / "regions.csv", region_csv(result).encode())
            completed.append(sample.id)
    except Exception as exc:
        error = type(exc).__name__
        raise
    finally:
        if adapter is not None:
            adapter.close()
        environment = {
            name: importlib.metadata.version(name)
            for name in ["xai-vision", "numpy", "pillow", "pydantic"]
        }
        for name in ["torch", "torchvision"]:
            try:
                environment[name] = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                pass
        environment.update(python=platform.python_version(), platform=platform.platform())
        manifest = RunManifest(
            run_id=str(uuid4()),
            status="failed" if error else "completed",
            config=config,
            dataset_sha256=hashlib.sha256(raw).hexdigest(),
            code=code_identity(config_file.parent),
            environment=environment,
            started_at=started,
            finished_at=datetime.now(UTC).isoformat(),
            samples=completed,
            error=error,
        )
        atomic_write(output / "run.json", manifest.model_dump_json(indent=2).encode() + b"\n")
    return output
