"""Lazy registry: model-specific imports and preprocessing live behind adapters."""

from collections.abc import Callable
from typing import Protocol

import numpy as np
from PIL import Image

from xai_vision.contracts import ClassifierResponse, ModelSpec
from xai_vision.imaging import Pixels, pixels


class Classifier(Protocol):
    labels: list[str]

    def describe(self) -> dict: ...
    def prepare(self, image: Image.Image) -> tuple[Pixels, dict]: ...
    def infer(self, image: Pixels) -> ClassifierResponse: ...
    def close(self) -> None: ...


def response(logits: list[float]) -> ClassifierResponse:
    values = np.asarray(logits, dtype=np.float64)
    probs = np.exp(values - values.max())
    probs /= probs.sum()
    return ClassifierResponse(logits=logits, probabilities=probs.tolist())


class MockClassifier:
    """Known dependency: red pixels in the left half only. Not a learned model."""

    labels = ["left-red", "other"]

    def describe(self) -> dict:
        return {
            "id": "mock-left-red",
            "adapter_version": "1.0",
            "weights": "none",
            "device": "cpu",
            "dtype": "float32",
            "capabilities": ["classifier_probabilities"],
        }

    def prepare(self, image: Image.Image) -> tuple[Pixels, dict]:
        return pixels(image), {
            "policy": "identity",
            "size": list(image.size),
            "normalization": "none",
        }

    def infer(self, image: Pixels) -> ClassifierResponse:
        signal = float(image[:, : image.shape[1] // 2, 0].mean())
        return response([4 * signal - 2, 0])

    def close(self) -> None:
        pass


class TorchvisionClassifier:
    def __init__(self, spec: ModelSpec) -> None:
        try:
            import torch
            from torchvision import models
        except ImportError as exc:
            raise RuntimeError("Install classifier support: uv sync --extra classifiers") from exc
        choices = {
            "resnet18": (models.resnet18, models.ResNet18_Weights.IMAGENET1K_V1),
            "mobilenet_v3_small": (
                models.mobilenet_v3_small,
                models.MobileNet_V3_Small_Weights.IMAGENET1K_V1,
            ),
        }
        constructor, weights = choices[spec.id]
        self.spec = spec
        self.weights = weights
        self.transform = weights.transforms()
        try:
            self.model = constructor(weights=weights).to(device="cpu", dtype=torch.float32).eval()
        except (OSError, RuntimeError) as exc:
            raise RuntimeError(f"Official weights unavailable for {spec.id}") from exc
        self.labels = list(weights.meta["categories"])

    def describe(self) -> dict:
        return {
            "id": self.spec.id,
            "adapter_version": "1.0",
            "weights": str(self.weights),
            "weights_url": self.weights.url,
            "device": "cpu",
            "dtype": "float32",
            "capabilities": ["classifier_probabilities"],
        }

    def prepare(self, image: Image.Image) -> tuple[Pixels, dict]:
        from torchvision.transforms import functional as F

        transform = self.transform
        resized = F.resize(
            image,
            transform.resize_size,
            interpolation=transform.interpolation,
            antialias=transform.antialias,
        )
        view = F.center_crop(resized, transform.crop_size)
        left = int(round((resized.width - view.width) / 2))
        top = int(round((resized.height - view.height) / 2))
        return pixels(view), {
            "policy": "resize_center_crop_then_pixel_intervention",
            "resized_size": list(resized.size),
            "size": list(view.size),
            "crop_origin": [left, top],
            "scale_xy": [resized.width / image.width, resized.height / image.height],
            "interpolation": str(transform.interpolation),
            "antialias": transform.antialias,
            "mean": transform.mean,
            "std": transform.std,
        }

    def infer(self, image: Pixels) -> ClassifierResponse:
        import torch

        tensor = torch.from_numpy(image.copy()).permute(2, 0, 1)
        mean = torch.tensor(self.transform.mean)[:, None, None]
        std = torch.tensor(self.transform.std)[:, None, None]
        with torch.inference_mode():
            logits = self.model(((tensor - mean) / std).unsqueeze(0))[0].tolist()
        return response(logits)

    def close(self) -> None:
        # No persistent transport or device allocation beyond this object's lifetime.
        pass


class Registry:
    def __init__(self) -> None:
        self._factories: dict[str, tuple[frozenset[str], Callable[[ModelSpec], Classifier]]] = {}

    def register(
        self, name: str, capabilities: frozenset[str], factory: Callable[[ModelSpec], Classifier]
    ) -> None:
        if name in self._factories:
            raise ValueError(f"Duplicate model ID: {name}")
        self._factories[name] = (capabilities, factory)

    def create(self, spec: ModelSpec) -> Classifier:
        if spec.id not in self._factories:
            raise ValueError(f"Unknown model ID: {spec.id}")
        capabilities, factory = self._factories[spec.id]
        if "classifier_probabilities" not in capabilities:
            raise ValueError("Evaluation requires classifier probabilities")
        return factory(spec)

    def names(self) -> list[str]:
        return sorted(self._factories)


def default_registry() -> Registry:
    registry = Registry()
    for name in ["resnet18", "mobilenet_v3_small"]:
        registry.register(name, frozenset({"classifier_probabilities"}), TorchvisionClassifier)
    registry.register(
        "mock-left-red", frozenset({"classifier_probabilities"}), lambda _: MockClassifier()
    )
    return registry
