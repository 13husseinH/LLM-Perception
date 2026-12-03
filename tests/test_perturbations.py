"""M3 geometry, evidence, artifact and protocol invariants."""

import hashlib
import io
import json

import numpy as np
import pytest
from PIL import Image

from xai_vision.contracts import Box
from xai_vision.controlled_scenes import generate_controlled_scenes
from xai_vision.generative_adapters import AnthropicAdapter, MockGenerative
from xai_vision.generative_contracts import GenerativeModel, MultimodalConfig
from xai_vision.multimodal import estimate, recompute, run_multimodal
from xai_vision.perturbations import (
    Intervention,
    apply_intervention,
    matched_control,
    region_mask,
    segmentation_mask,
)


@pytest.mark.parametrize("shape", [(1, 1), (7, 11), (13, 9)])
@pytest.mark.parametrize("kind", ["constant", "noise", "blur"])
def test_support_and_determinism(shape, kind):
    h, w = shape
    rng = np.random.default_rng(13)
    source = rng.random((h, w, 3), dtype=np.float32)
    before = source.copy()
    mask = region_mask(w, h, [Box(x1=0, y1=0, x2=max(1, w // 2), y2=h)])
    spec = Intervention(kind=kind, seed=17)
    changed, actual = apply_intervention(source, mask, spec)
    assert np.array_equal(before, source)
    assert np.array_equal(changed[~mask], source[~mask])
    assert not (actual & ~mask).any()
    assert np.array_equal(changed, apply_intervention(source, mask, spec)[0])
    assert 0 <= changed.min() <= changed.max() <= 1
    assert changed.dtype == np.float32


def test_segmentation_and_matching():
    support = region_mask(11, 9, [Box(x1=1, y1=1, x2=3, y2=4), Box(x1=2, y1=2, x2=5, y2=3)])
    assert support.sum() == 8  # Overlaps are a union, never counted twice.
    image = Image.fromarray(support.astype(np.uint8) * 255)
    assert np.array_equal(segmentation_mask(image, (11, 9)), support)
    control = matched_control(support, support, 4)
    assert control.sum() == support.sum()
    assert not (control & support).any()
    assert np.array_equal(control, matched_control(support, support, 4))
    with pytest.raises(ValueError, match="Impossible"):
        matched_control(support, np.ones_like(support), 4)
    with pytest.raises(ValueError, match="canonical"):
        segmentation_mask(image.resize((22, 18)), (11, 9))
    with pytest.raises(ValueError, match="nonbinary"):
        segmentation_mask(Image.new("L", (11, 9), 127), (11, 9))
    with pytest.raises(ValueError, match="clipping"):
        region_mask(2, 2, [Box(x1=0, y1=0, x2=3, y2=2)])
    with pytest.raises(ValueError):
        apply_intervention(np.ones((2, 2, 3), np.float32), np.ones((1, 2), bool), Intervention())
    with pytest.raises(ValueError):
        apply_intervention(np.full((2, 2, 3), np.nan), np.ones((2, 2), bool), Intervention())
    with pytest.raises(ValueError):
        apply_intervention(np.full((2, 2, 3), 2), np.ones((2, 2), bool), Intervention())
    with pytest.raises(ValueError):
        region_mask(0, 3, [])
    with pytest.raises(ValueError):
        matched_control(support, support.astype(int), 1)
    with pytest.raises(ValueError):
        matched_control(np.ones((257, 256), bool), np.ones((257, 256), bool), 1)


def test_controlled_protocol_geometry_and_answers():
    conditions, assets = generate_controlled_scenes(20261128)
    lookup = {(c.sample_id, c.kind): c for c in conditions}
    assert len(conditions) == 240

    def read(name):
        return np.asarray(Image.open(io.BytesIO(assets[name])))

    for c in conditions:
        d = c.intervention
        intended, actual = read(d.support) > 0, read(d.changed_support) > 0
        assert int(intended.sum()) == c.intended_pixels
        assert int(actual.sum()) == c.changed_pixels
        assert not (actual & ~intended).any()
        assert hashlib.sha256(assets[d.support]).hexdigest() == d.support_sha256
        original = read(lookup[c.sample_id, "original"].image)
        if c.image:
            assert np.array_equal(actual, np.any(read(c.image) != original, axis=2))
        if d.matched_to:
            relevant = lookup[c.sample_id, d.matched_to]
            assert c.intended_pixels == relevant.intended_pixels
            assert c.changed_pixels == relevant.changed_pixels
            assert not (intended & (read(d.evidence_support) > 0)).any()
        if c.kind in {"blur", "noise", "segmentation"}:
            assert c.answerable is None and d.status == "uncertain"
        if c.kind == "counterfactual":
            assert c.expected != lookup[c.sample_id, "original"].expected
            assert c.answerable and d.status == "altered"


def test_m3_run_report_recompute_and_exclusions(tmp_path):
    config = MultimodalConfig(protocol="controlled-evidence-1.0", selection="pilot", repeat_count=1)
    assert estimate(config)["observations"] == 120
    output = tmp_path / "m3"
    run_multimodal(config, MockGenerative(config.model), output)
    metrics = json.loads((output / "metrics.json").read_bytes())
    assert metrics == recompute(output)
    assert metrics["primary"]["uncertain_answerability"] == 36
    rates = {m["id"]: m for m in metrics["primary"]["metrics"]}
    assert rates["accuracy"]["denominator"] == 48
    assert rates["abstention_recall"]["denominator"] == 36
    assert rates["operational_coverage"]["denominator"] == 120
    assert sum(g["planned"] for g in metrics["by_area"].values()) == 120
    assert "Area strata" in (output / "report.html").read_text()
    mask = next((output / "masks").glob("*.png"))
    mask.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="mask checksum"):
        recompute(output)


def test_anthropic_configuration_rejected_before_client():
    with pytest.raises(ValueError, match="temperature"):
        GenerativeModel(
            provider="anthropic", model="claude-haiku-4-5-20251001", settings={"temperature": 1.5}
        )
    with pytest.raises(ValueError, match="API key"):
        AnthropicAdapter(
            GenerativeModel(provider="anthropic", model="claude-haiku-4-5-20251001"), " "
        )
    with pytest.raises(ValueError, match="Anthropic profile"):
        AnthropicAdapter(GenerativeModel(), "fixture")
