import hashlib
import json
import os
import subprocess
import sys
from unittest.mock import Mock

import numpy as np
import pytest
from PIL import Image
from pydantic import ValidationError

from backend import service
from xai_vision import cli, storage
from xai_vision.adapters import (
    MockClassifier,
    Registry,
    TorchvisionClassifier,
    default_registry,
    response,
)
from xai_vision.contracts import (
    Box,
    ClassifierResponse,
    Dataset,
    EvaluationConfig,
    ModelSpec,
    Perturbation,
    RunConfig,
)
from xai_vision.engine import evaluate
from xai_vision.imaging import canonical, display, perturb, pixel_hash, regions
from xai_vision.metrics import fixed_target_delta
from xai_vision.reporting import boxes, coverage_map, heatmap, region_csv


def fixture_run(tmp_path):
    cli.generate(tmp_path / "data")
    config = RunConfig(
        dataset="data/manifest.json", output="run", model=ModelSpec(id="mock-left-red")
    )
    path = tmp_path / "config.json"
    path.write_text(config.model_dump_json())
    return path


@pytest.mark.parametrize("grid", [2, 3, 6])
def test_geometry_and_support(grid):
    source = np.random.default_rng(4).random((17, 19, 3), dtype=np.float32)
    before = source.copy()
    coverage = np.zeros((17, 19))
    for _, kind, box in regions(19, 17, grid):
        if kind == "grid":
            coverage[box.y1 : box.y2, box.x1 : box.x2] += 1
        for fill in ["constant", "mean", "noise", "legacy_zero"]:
            conf = Perturbation(fill=fill, seed=8)
            changed = perturb(source, box, conf, 8)
            outside = np.ones((17, 19), dtype=bool)
            outside[box.y1 : box.y2, box.x1 : box.x2] = False
            np.testing.assert_array_equal(changed[outside], source[outside])
            assert changed.dtype == np.float32 and 0 <= changed.min() <= changed.max() <= 1
            np.testing.assert_array_equal(changed, perturb(source, box, conf, 8))
    np.testing.assert_array_equal(source, before)
    assert np.all(coverage == 1)


def test_fill_values_noise_seed_and_validation():
    source = np.full((8, 8, 3), 0.5, dtype=np.float32)
    box = Box(x1=1, y1=1, x2=7, y2=7)
    assert np.all(perturb(source, box, Perturbation(), 0)[1:7, 1:7] == 0)
    np.testing.assert_array_equal(perturb(source, box, Perturbation(fill="mean"), 0), source)
    legacy = perturb(source, box, Perturbation(fill="legacy_zero"), 0)
    np.testing.assert_allclose(legacy[2, 2], [0.485, 0.456, 0.406])
    assert not np.array_equal(
        perturb(source, box, Perturbation(fill="noise"), 1),
        perturb(source, box, Perturbation(fill="noise"), 2),
    )
    for bad in [np.zeros((8, 8)), source * np.nan, source * 3]:
        with pytest.raises(ValueError):
            perturb(bad, box, Perturbation(), 0)
    with pytest.raises(ValueError):
        perturb(source, Box(x1=0, y1=0, x2=9, y2=9), Perturbation(), 0)
    with pytest.raises(ValueError):
        regions(2, 2, 3)
    for args in [dict(seed=-1), dict(fill="bad"), dict(noise_std=float("nan")), dict(unknown=True)]:
        with pytest.raises(ValidationError):
            Perturbation(**args)
    with pytest.raises(ValidationError):
        Box(x1=1, y1=1, x2=1, y2=2)
    with pytest.raises(ValidationError):
        ModelSpec(device="cuda")
    with pytest.raises(ValidationError):
        RunConfig(schema_version="2.0", dataset="d", output="o")


def test_signed_metrics_class_switch_and_bad_responses():
    before = ClassifierResponse(logits=[1, 0], probabilities=[0.8, 0.2])
    after = ClassifierResponse(logits=[0, 1], probabilities=[0.3, 0.7])
    metric = fixed_target_delta(before, after)
    assert metric.target == 0 and metric.prediction_flip and metric.value == pytest.approx(0.5)
    raised = ClassifierResponse(logits=[1, 0], probabilities=[0.85, 0.15])
    assert fixed_target_delta(before, raised).value == pytest.approx(-0.05)
    with pytest.raises(ValueError):
        fixed_target_delta(before, response([1, 2, 3]))
    for probs, logits in [([0.8, 0.8], [1, 0]), ([-0.1, 1.1], [1, 0]), ([0.5, 0.5], [1, 2, 3])]:
        with pytest.raises(ValidationError):
            ClassifierResponse(probabilities=probs, logits=logits)


def test_known_dependency_single_original_and_reporting():
    adapter = MockClassifier()
    adapter.infer = Mock(wraps=adapter.infer)
    source = Image.new("RGB", (24, 24), "red")
    result, view = evaluate(
        source, adapter, EvaluationConfig(perturbation=Perturbation(grid_size=2))
    )
    assert adapter.infer.call_count == 14  # one original + 13 masks
    assert result.original.probabilities[0] == pytest.approx(1 / (1 + np.exp(-2)))
    grid = result.observations[:4]
    assert grid[0].metric.value > 0 and grid[1].metric.value == 0
    assert grid[2].metric.value > 0 and grid[3].metric.value == 0
    subset = result.model_copy(update={"observations": [grid[0], grid[0]]})
    values = coverage_map(subset, (24, 24))
    assert values[0, 0] == pytest.approx(grid[0].metric.value)
    assert values[0, 23] == 0
    negative = grid[0].model_copy(
        update={"metric": grid[0].metric.model_copy(update={"value": -0.5})}
    )
    neg = result.model_copy(update={"observations": [negative]})
    assert coverage_map(neg, (24, 24))[0, 0] == -0.5
    image = heatmap(neg, view)
    assert image.height == 76
    assert boxes(neg, view).getpixel((0, 0)) == (30, 115, 255)
    assert "signed_delta" in region_csv(result)
    empty = result.model_copy(update={"observations": []})
    np.testing.assert_array_equal(coverage_map(empty, (24, 24)), 0)
    assert boxes(empty, view).tobytes() == display(view).tobytes()


def test_engine_rejects_bad_capabilities_labels_and_legacy():
    adapter = MockClassifier()
    image = Image.new("RGB", (12, 12))
    with pytest.raises(ValueError, match="legacy_zero"):
        evaluate(image, adapter, EvaluationConfig(perturbation=Perturbation(fill="legacy_zero")))
    adapter.describe = lambda: {"capabilities": []}
    with pytest.raises(ValueError, match="probabilities"):
        evaluate(image, adapter, EvaluationConfig())
    adapter = MockClassifier()
    adapter.labels = []
    with pytest.raises(ValueError, match="Label"):
        evaluate(image, adapter, EvaluationConfig())


def test_registry_and_service_share_engine(monkeypatch):
    registry = default_registry()
    assert isinstance(registry.create(ModelSpec(id="mock-left-red")), MockClassifier)
    with pytest.raises(ValueError, match="Unknown"):
        registry.create(ModelSpec(id="missing"))
    with pytest.raises(ValueError, match="Duplicate"):
        registry.register("resnet18", frozenset(), lambda _: MockClassifier())
    registry.register("unsupported", frozenset(), lambda _: MockClassifier())
    with pytest.raises(ValueError, match="requires"):
        registry.create(ModelSpec(id="unsupported"))
    monkeypatch.setattr(service, "get_adapter", lambda _: MockClassifier())
    source = Image.new("RGB", (24, 24), "red")
    api = service.analyze_image(source, "mock-left-red", 2, "constant", 0, 0.15, 3)
    expected, _ = evaluate(
        source,
        MockClassifier(),
        EvaluationConfig(
            model=ModelSpec(id="mock-left-red"), perturbation=Perturbation(grid_size=2)
        ),
    )
    assert api.evaluation["original"] == expected.original.model_dump()
    assert sorted(r.signed_delta for r in api.all_regions) == sorted(
        o.metric.value for o in expected.observations
    )
    assert len(api.top_regions) == 3


def test_torchvision_adapter_with_tiny_model(monkeypatch):
    import torch
    from torchvision import models

    class Tiny(torch.nn.Module):
        def forward(self, x):
            means = x.mean((2, 3))
            return means[:, :2]

    monkeypatch.setattr(models, "resnet18", lambda **_: Tiny())
    adapter = TorchvisionClassifier(ModelSpec())
    image = Image.new("RGB", (311, 245), "red")
    view, meta = adapter.prepare(image)
    transform = adapter.weights.transforms()
    original = transform(image)
    reconstructed = (
        torch.from_numpy(view.copy()).permute(2, 0, 1) - torch.tensor(transform.mean)[:, None, None]
    ) / torch.tensor(transform.std)[:, None, None]
    torch.testing.assert_close(original, reconstructed)
    assert meta["size"] == [224, 224]
    assert len(adapter.infer(view).logits) == 2
    assert "IMAGENET1K_V1" in adapter.describe()["weights"]
    adapter.close()

    def fail(**_):
        raise OSError("no weights")

    monkeypatch.setattr(models, "resnet18", fail)
    with pytest.raises(RuntimeError, match="unavailable"):
        TorchvisionClassifier(ModelSpec())


def test_artifact_roundtrip_recompute_and_failure(tmp_path):
    path = fixture_run(tmp_path)
    output = storage.run(path)
    manifest = json.loads((output / "run.json").read_text())
    assert manifest["status"] == "completed"
    from xai_vision.contracts import Evaluation, Observation

    result = Evaluation.model_validate_json((output / "shapes/evaluation.json").read_bytes())
    view = np.fromfile(output / "shapes/view.f32", dtype="<f4").reshape(224, 224, 3)
    assert pixel_hash(view) == result.image_metadata["view_sha256"]
    for line in (output / "shapes/observations.jsonl").read_text().splitlines():
        obs = Observation.model_validate_json(line)
        assert fixed_target_delta(result.original, obs.response) == obs.metric
        content = (output / "shapes/conditions" / f"{obs.condition.id}.f32").read_bytes()
        assert hashlib.sha256(content).hexdigest() == obs.condition.image_sha256
    with pytest.raises(FileExistsError):
        storage.run(path)
    conf = RunConfig.model_validate_json(path.read_bytes()).model_copy(update={"output": "failed"})
    path.write_text(conf.model_dump_json())
    registry = Registry()
    registry.register(
        "mock-left-red",
        frozenset({"classifier_probabilities"}),
        lambda _: (_ for _ in ()).throw(RuntimeError("failure")),
    )
    with pytest.raises(RuntimeError):
        storage.run(path, registry)
    assert json.loads((tmp_path / "failed/run.json").read_text())["status"] == "failed"


def test_storage_validation_and_atomic_cleanup(tmp_path, monkeypatch):
    path = fixture_run(tmp_path)
    (tmp_path / "data/scene.png").write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        storage.run(path)
    with pytest.raises(ValueError, match="inside"):
        storage.safe_child(tmp_path, "../outside.png")
    dataset = Dataset.model_validate_json((tmp_path / "data/manifest.json").read_bytes())
    with pytest.raises(ValidationError, match="Duplicate"):
        Dataset(**{**dataset.model_dump(), "samples": dataset.samples * 2})

    def fail(*_):
        raise OSError("replace failed")

    monkeypatch.setattr(storage.os, "replace", fail)
    with pytest.raises(OSError):
        storage.atomic_write(tmp_path / "atomic/file", b"new")
    assert not list((tmp_path / "atomic").iterdir())
    identity = storage.code_identity(tmp_path)
    assert identity["commit"] is None and identity["dirty"] is None
    assert len(identity["source_sha256"]) == 64


def test_cli_installed_outside_repository(tmp_path):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    command = [sys.executable, "-m", "xai_vision.cli"]
    generated = subprocess.run(
        command + ["generate", "--output", "data"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert generated.returncode == 0, generated.stderr
    config = RunConfig(
        dataset="data/manifest.json", output="run", model=ModelSpec(id="mock-left-red")
    )
    (tmp_path / "config.json").write_text(config.model_dump_json())
    execution = subprocess.run(
        command + ["run", "--config", "config.json"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert execution.returncode == 0, execution.stderr
    failed = subprocess.run(
        command + ["run", "--config", "missing.json"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    assert failed.returncode == 1 and "xai-vision:" in failed.stderr


def test_canonical_orientation_and_limits(monkeypatch):
    source = Image.new("RGB", (12, 8))
    source.getexif()[274] = 6
    assert canonical(source).size == (8, 12)
    source = Mock(width=9000, height=1, size=(9000, 1))
    with pytest.raises(ValueError, match="limits"):
        canonical(source)
    source = Mock(width=2, height=2, size=(2, 2), n_frames=2)
    with pytest.raises(ValueError, match="Single"):
        canonical(source)


def test_optional_dependency_error_and_lazy_import(monkeypatch):
    import builtins

    original = builtins.__import__

    def missing(name, *args, **kwargs):
        if name == "torch":
            raise ImportError("not installed")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", missing)
    assert isinstance(default_registry().create(ModelSpec(id="mock-left-red")), MockClassifier)
    with pytest.raises(RuntimeError, match="extra classifiers"):
        TorchvisionClassifier(ModelSpec())


def test_cli_in_process_and_seeded_regression(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["xai-vision", "generate", "--output", str(tmp_path / "data")])
    cli.main()
    config = RunConfig(
        dataset="data/manifest.json",
        output="one",
        model=ModelSpec(id="mock-left-red"),
        perturbation=Perturbation(fill="noise", seed=87),
    )
    path = tmp_path / "config.json"
    path.write_text(config.model_dump_json())
    monkeypatch.setattr(sys, "argv", ["xai-vision", "run", "--config", str(path)])
    cli.main()
    path.write_text(config.model_copy(update={"output": "two"}).model_dump_json())
    cli.main()
    first = json.loads((tmp_path / "one/shapes/evaluation.json").read_text())
    second = json.loads((tmp_path / "two/shapes/evaluation.json").read_text())
    for a, b in zip(first["observations"], second["observations"], strict=True):
        assert (
            a["condition"] == b["condition"]
            and a["response"] == b["response"]
            and a["metric"] == b["metric"]
        )
    with pytest.raises(SystemExit) as error:
        cli.main()
    assert error.value.code == 1 and "xai-vision:" in capsys.readouterr().err


def test_partial_failure_preserves_original_and_completed_conditions(tmp_path):
    path = fixture_run(tmp_path)

    class Failing(MockClassifier):
        calls = 0

        def infer(self, image):
            self.calls += 1
            if self.calls == 3:
                raise RuntimeError("simulated failure")
            return super().infer(image)

    registry = Registry()
    registry.register("mock-left-red", frozenset({"classifier_probabilities"}), lambda _: Failing())
    with pytest.raises(RuntimeError):
        storage.run(path, registry)
    assert (tmp_path / "run/shapes/original.json").is_file()
    assert (tmp_path / "run/shapes/conditions/grid-0-0.json").is_file()
    assert not (tmp_path / "run/shapes/evaluation.json").exists()
    assert json.loads((tmp_path / "run/run.json").read_text())["status"] == "failed"
