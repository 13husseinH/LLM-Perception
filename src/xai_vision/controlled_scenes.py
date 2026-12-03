"""M3 protocol: explicit support, two matched areas, and conservative answerability."""

import hashlib
import io
from typing import Literal

import numpy as np
from PIL import Image

from xai_vision.contracts import Box
from xai_vision.generative_contracts import InterventionEvidence, SceneCondition
from xai_vision.imaging import display, pixels, png_bytes
from xai_vision.perturbations import Intervention, apply_intervention, matched_control, region_mask
from xai_vision.scenes import EVIDENCE, generate_scenes


def generate_controlled_scenes(seed: int) -> tuple[list[SceneCondition], dict[str, bytes]]:
    base, old_images = generate_scenes(seed)
    result: list[SceneCondition] = []
    assets: dict[str, bytes] = {}
    for original in (c for c in base if c.kind == "original"):
        assert original.image is not None
        source = Image.open(io.BytesIO(old_images[original.image])).convert("RGB")
        array = pixels(source)
        index = int(original.sample_id[-2:])
        local_seed = (seed + index) % 2**32
        evidence = region_mask(256, 256, [EVIDENCE])
        large = region_mask(256, 256, [Box(x1=0, y1=0, x2=256, y2=128)])
        # Segmentation is the exact visible target foreground. Its outline may leak
        # count/shape, so its removal never receives an unsupported unanswerable label.
        segment = np.any(np.asarray(source) != 250, axis=2) & evidence
        control = matched_control(evidence, large, local_seed)
        large_control = matched_control(large, large, local_seed)
        counter = next(
            c for c in base if c.sample_id == original.sample_id and c.kind == "counterfactual"
        )
        assert counter.image is not None
        alternative = Image.open(io.BytesIO(old_images[counter.image])).convert("RGB")
        zero = np.zeros_like(evidence)
        for kind in (
            "original",
            "relevant",
            "irrelevant",
            "relevant_large",
            "irrelevant_large",
            "blur",
            "noise",
            "segmentation",
            "image_free",
            "counterfactual",
        ):
            support = {
                "original": zero,
                "image_free": zero,
                "counterfactual": evidence,
                "relevant": evidence,
                "irrelevant": control,
                "relevant_large": large,
                "irrelevant_large": large_control,
                "blur": evidence,
                "noise": evidence,
                "segmentation": segment,
            }[kind]
            spec = Intervention.model_validate(
                {"kind": kind if kind in {"blur", "noise"} else "constant", "seed": local_seed}
            )
            if kind in {"original", "image_free"}:
                changed_image = source
            elif kind == "counterfactual":
                changed_image = alternative
            else:
                changed, _ = apply_intervention(array, support, spec)
                changed_image = display(changed)
            actual = np.any(np.asarray(changed_image) != np.asarray(source), axis=2)
            if np.any(actual & ~support):
                raise ValueError("Condition changes pixels outside declared support")
            state: Literal["removed", "uncertain", "altered", "retained"] = (
                "removed"
                if kind in {"relevant", "relevant_large", "image_free"}
                else "uncertain"
                if kind in {"blur", "noise", "segmentation"}
                else "altered"
                if kind == "counterfactual"
                else "retained"
            )
            answerable = None if state == "uncertain" else state != "removed"
            expected = (
                (counter.expected if kind == "counterfactual" else original.expected)
                if answerable
                else None
            )
            stem = f"{original.sample_id}-{kind}"

            def mask_asset(suffix: str, mask: np.ndarray, stem: str = stem) -> tuple[str, str]:
                name = f"masks/{stem}-{suffix}.png"
                content = png_bytes(Image.fromarray(mask.astype(np.uint8) * 255))
                assets[name] = content
                return name, hashlib.sha256(content).hexdigest()

            support_name, support_hash = mask_asset("intended", support)
            changed_name, changed_hash = mask_asset("changed", actual)
            evidence_name, evidence_hash = mask_asset("evidence", evidence)
            image_name = None if kind == "image_free" else f"images/{stem}.png"
            content = png_bytes(changed_image)
            if image_name:
                assets[image_name] = content
            details = InterventionEvidence(
                status=state,
                rationale={
                    "removed": "Opaque full evidence region removal, or no image supplied",
                    "uncertain": "Residual color, geometry or mask outline may retain task evidence; excluded from answerability metrics",
                    "retained": "Original evidence region is unchanged",
                    "altered": "Constructed alternative changes only target evidence with known new answer",
                }[state],
                width=256,
                height=256,
                seed=local_seed,
                operation=kind
                if kind in {"original", "counterfactual", "image_free"}
                else spec.kind,
                parameters={}
                if kind in {"original", "counterfactual", "image_free"}
                else spec.model_dump(mode="json"),
                support=support_name,
                support_sha256=support_hash,
                changed_support=changed_name,
                changed_support_sha256=changed_hash,
                evidence_support=evidence_name,
                evidence_support_sha256=evidence_hash,
                area_fraction=float(support.mean()),
                pair_id=original.sample_id,
                matched_to={"irrelevant": "relevant", "irrelevant_large": "relevant_large"}.get(
                    kind
                ),
            )
            result.append(
                SceneCondition.model_validate(
                    {
                        **original.model_dump(),
                        "kind": kind,
                        "answerable": answerable,
                        "expected": expected,
                        "image": image_name,
                        "image_sha256": hashlib.sha256(content).hexdigest() if image_name else None,
                        "intervention_box": None,
                        "intended_pixels": int(support.sum()),
                        "changed_pixels": int(actual.sum()),
                        "intervention": details,
                    }
                )
            )
    return result, assets
