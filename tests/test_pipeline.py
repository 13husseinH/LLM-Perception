import base64
from io import BytesIO
from unittest.mock import Mock

import pytest
import torch
from PIL import Image
from torch import nn

from backend import service
from models import zoo
from modules.masker import ImageMasker
from modules.scorer import ImageScorer
from modules.visualizer import ImportanceVisualizer


class TinyClassifier(nn.Module):
    def forward(self, image):
        signal = image.mean(dim=(1, 2, 3))
        return torch.stack((signal, -signal), dim=1)


def test_fixed_original_target_when_masked_class_changes():
    original = torch.ones(3, 12, 12)
    masked = ImageMasker().build_result(-original, 0, 12, 0, 12, "grid", "all")
    score = ImageScorer().score(TinyClassifier(), original, [masked])[0]
    assert score["target_class"] == 0
    assert score["original_confidence"] == pytest.approx(torch.sigmoid(torch.tensor(2.0)).item())
    assert score["masked_confidence"] == pytest.approx(torch.sigmoid(torch.tensor(-2.0)).item())
    assert score["importance"] == pytest.approx(0.761594, abs=1e-6)


@pytest.mark.parametrize("grid", [2, 3, 6])
def test_grid_covers_nondivisible_image_without_mutating_source(grid):
    original = torch.ones(3, 17, 19)
    coverage = torch.zeros(17, 19)
    regions = ImageMasker().mask_grid(original, grid)
    assert len(regions) == grid * grid
    for region in regions:
        y1, y2, x1, x2 = region["bbox"]
        coverage[y1:y2, x1:x2] += 1
        expected = original.clone()
        expected[:, y1:y2, x1:x2] = 0
        assert torch.equal(expected, region["image"])
    assert torch.all(coverage == 1)
    assert torch.all(original == 1)


def test_all_mask_families_have_valid_support():
    original = torch.arange(3 * 20 * 24, dtype=torch.float32).reshape(3, 20, 24)
    regions = ImageMasker(fill_mode="mean").generate_all(original, 3)
    assert len(regions) == 18
    assert {r["mask_type"] for r in regions} == {"grid", "corner", "border", "center"}
    for r in regions:
        y1, y2, x1, x2 = r["bbox"]
        assert 0 <= y1 < y2 <= 20 and 0 <= x1 < x2 <= 24
        outside = torch.ones_like(original, dtype=torch.bool)
        outside[:, y1:y2, x1:x2] = False
        assert torch.equal(r["image"][outside], original[outside])
        assert torch.allclose(r["image"][:, y1:y2, x1:x2].mean((1, 2)), original.mean((1, 2)))


def test_noise_does_not_modify_outside_mask():
    # Do not freeze the known normalized-noise clipping defect as correct semantics.
    original = torch.randn(3, 20, 20)
    region = ImageMasker(fill_mode="noise").mask_center(original)[0]
    y1, y2, x1, x2 = region["bbox"]
    outside = torch.ones_like(original, dtype=torch.bool)
    outside[:, y1:y2, x1:x2] = False
    assert torch.equal(original[outside], region["image"][outside])
    with pytest.raises(ValueError, match="fill_mode"):
        ImageMasker(fill_mode="bad").fill_region(original, 0, 2, 0, 2)


def test_service_produces_valid_aligned_images_and_ranked_regions(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    monkeypatch.setattr(
        service,
        "load_model_bundle",
        lambda *_: (TinyClassifier(), lambda _: torch.ones(3, 24, 24), ["positive", "negative"]),
    )
    result = service.analyze_image(Image.new("RGB", (50, 30)), "fake", 2, "constant", 0, 0.15, 3)
    assert result.class_name == "positive"
    assert len(result.all_regions) == 13 and len(result.top_regions) == 3
    assert [r.rank for r in result.all_regions] == list(range(1, 14))
    assert result.all_regions == sorted(
        result.all_regions, key=lambda r: r.importance, reverse=True
    )
    for encoded in [result.analysis_image, result.heatmap_overlay_image, result.box_overlay_image]:
        with Image.open(BytesIO(base64.b64decode(encoded))) as image:
            assert image.size == (24, 24)
    monkeypatch.setattr(
        service,
        "load_model_bundle",
        lambda *_: (TinyClassifier(), lambda _: torch.ones(3, 24, 24), None),
    )
    assert (
        service.analyze_image(Image.new("RGB", (24, 24)), "fake", 2, "mean", 0, 0.1, 1).class_name
        == "0"
    )


def test_empty_visualizations_preserve_image():
    image = Image.new("RGB", (20, 20), "red")
    visualizer = ImportanceVisualizer()
    assert visualizer.render_box_overlay(image, []).tobytes() == image.tobytes()
    assert visualizer.render_heatmap_overlay(image, []).tobytes() == image.tobytes()


def test_model_loading_paths_and_cache(monkeypatch):
    constructor = Mock(return_value=TinyClassifier())
    weights = Mock()
    weights.meta = {"categories": ["first"]}
    monkeypatch.setitem(zoo._SUPPORTED_MODELS, "tiny", (constructor, weights))
    model, selected = zoo.load_model("tiny")
    assert not model.training and selected is weights
    assert zoo.get_categories(weights) == ["first"]
    assert zoo.get_categories(None) is None
    assert callable(zoo.get_preprocess(None))
    assert zoo.load_model("tiny", pretrained=False)[1] is None
    with pytest.raises(ValueError, match="Unsupported"):
        zoo.load_model("missing")
    constructor.side_effect = OSError("unavailable")
    with pytest.raises(RuntimeError, match="pretrained"):
        zoo.load_model("tiny")
    service._MODEL_CACHE.clear()
    loader = Mock(return_value=(TinyClassifier(), weights))
    monkeypatch.setattr(service, "load_model", loader)
    assert service.load_model_bundle("tiny", "cpu") is service.load_model_bundle("tiny", "cpu")
    assert loader.call_count == 1
    service._MODEL_CACHE.clear()
