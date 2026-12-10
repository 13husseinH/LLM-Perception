# Classifier experiments (M1)

## Run and inspect

From a checkout with CPython 3.12 and uv 0.13.10:

```text
uv sync --locked --group dev --extra classifiers
uv run --locked xai-vision generate --output data/demo
uv run --locked --extra classifiers xai-vision run --config examples/classifier.json
uv run --locked xai-vision run --config examples/mock.json
```

The first ResNet18 request may download official weights. `mock-left-red` needs no weights, torch, GPU, credentials or external calls. For a lean mock environment, omit `--extra classifiers`. Windows Application Control may block generated `.exe` launchers: replace `xai-vision` with `python -m xai_vision.cli` in the same command. No policy changes are required. `generate` and `run` refuse to overwrite existing destinations; choose new paths in a copied config for another run.

Dataset and output paths resolve relative to the config file. Sample image paths resolve inside the dataset-manifest directory; escaping paths and symlink escapes are rejected. JSON rejects unknown fields and unsupported schema versions. Manifests contain stable sample IDs, SHA-256 source checksums, dataset version/license/provenance. The generated scene is CC0 and an engine fixture, not an ImageNet accuracy benchmark. Run directories and source data are ignored by Git; publication is deliberate.

## Actual execution contract

1. Validate the config and image checksums before model creation. Supported device/dtype: CPU/float32. Unknown models, unsupported capabilities/settings and unsafe dataset paths fail explicitly.
2. Decode single-frame JPEG/PNG, apply EXIF orientation, convert to RGB. Alpha is discarded; ICC color conversion is not implemented. Retain canonical image and hash.
3. Adapter prepares its pixel model view. Torchvision uses the exact IMAGENET1K_V1 resize/interpolation/antialias/center-crop geometry. Record resized dimensions, x/y scales, crop origin and normalization. The mock uses identity geometry.
4. Infer the original once. Fix its argmax class (first index wins ties). Generate grid, four corner, four border and center regions. Boxes are `[x1,x2) x [y1,y2)` in the **model view**, not the uploaded image. Canonical-to-view coordinates use the recorded resize scales and crop offset; cropping discards source evidence.
5. Apply each intervention independently to the original float32 RGB view. Constant uses a scalar [0,1]; mean uses global per-channel view mean; noise is PCG64 Gaussian around that mean, clipped in pixel space. Per-condition seed is `(run_seed + plan_index) mod 2**32`; order is grid row-major, corners TL/TR/BL/BR, borders top/bottom/left/right, center. `legacy_zero` explicitly converts ImageNet normalized zero to RGB mean values; it is rejected for models without that normalization. Legacy normalized-noise behavior is not preserved.
6. Normalize inside the adapter and infer one condition at a time. Save all logits and softmax probabilities (stable float64 softmax of returned logits), original target, signed delta, prediction flip, intended and actually changed pixel counts. No duplicate original inference, batching, response cache or hidden repetitions.
7. Persist results and derive CSV/visualizations. Operational exceptions fail the run and preserve completed observations; they never become model answers or zeros. The manifest records a safe exception type; CLI exits nonzero. Hard process termination may leave a directory without a final manifest; it must not be treated as completed. Durable recovery is M5.

Pixel float hashes cover little-endian HWC float32 bytes. Their shape/encoding is in evaluation metadata. PNGs are rounded uint8 inspection copies, not exact replay inputs for noise. Canonical hashes cover canonical PNG bytes, while sample hashes cover the original file bytes.

## Artifacts

```text
run.json                    # run ID/status/config, dataset hash, code/version, times
config.json, dataset.json   # resolved config and original dataset manifest
<sample>/
  canonical.png, view.png, view.f32
  original.json             # preserved before condition execution
  evaluation.json           # full typed original + observations + metadata
  observations.jsonl        # portable per-condition records
  conditions/<id>.json      # atomically persisted as conditions finish
  conditions/<id>.f32       # exact float pixels actually sent to normalization
  conditions/<id>.png       # rounded inspection image
  conditions/<id>-support.png # intended binary region
  regions.csv, heatmap.png, boxes.png
```

Files are written through same-directory temporary files, flush/fsync and atomic replacement. The final manifest is the completion marker. No overwrite/resume promise; failed outputs must be inspected or a new output directory chosen. Config, data, package version, source-code digest, Git commit/dirty state when available, dependency versions, model weights, transforms, seeds and response latencies are recorded. Bitwise cross-library/platform reproducibility is not promised. Recompute `fixed_target_delta` from saved `ClassifierResponse` records without model calls.

## Compatibility and extension

`backend.main:app`, `/models`, `/analyze`, and successful legacy JSON fields remain available. `/analyze` adds `seed` (default zero); responses add `semantics_version="2.0"`, `signed_delta`, area, prediction flip and full `evaluation`. `importance` remains `max(0, signed_delta)` for old clients and is labeled legacy. Ranking and top boxes now use **absolute signed effect**, so probability increases are visible. Heatmaps include a legend below the image; their dimensions differ from the input. Clients must not interpret them as aligned mask arrays.

Default constant zero now means **black pixels**, not normalized ImageNet mean color. This is an intentional scientific correction. Existing scores must not be silently compared with M1 scores; legacy results have no M1 schema and are not automatically migrated. The undocumented `models/` and `modules/` Python helpers were removed instead of keeping duplicate implementations. Python integrations should use `xai_vision`; HTTP entry points remain compatible.

Add a classifier by implementing `describe`, `prepare`, `infer`, `close` and `labels`, then register an explicit factory with `classifier_probabilities`. Factories load optional dependencies lazily. Contract tests must establish consistent class mapping, finite valid responses, preprocessing, deterministic fixtures and failure handling. Never route generative responses through this classifier contract; M2 introduces its separate strategy.

Add an intervention in the validated schema and imaging implementation with support/domain/seed invariants. Add metrics as pure functions over saved records with hand calculations and semantic versions. Generated manifests demonstrate dataset extensions; real benchmark curation remains M5.

## README evidence

The README showed the two images below until its pre-publication rewrite, which left placeholders for new ones. The files stay here as M1 evidence.

`docs/assets/banner.svg` is original vector artwork, not measured data. `docs/assets/demo/comparison.png` is composed from actual M1 artifacts by `scripts/export_readme_demo.py`; no numerical contrast enhancement is applied. Source and model views differ because ResNet18 resizes/crops and the mock does not. Compressed evaluation records, run manifests and region CSVs accompany the image. Only generated, non-sensitive assets are exported.

The mock predicts `other` on this fixture, so removing red evidence **increases** its original-class probability (negative deltas). ResNet18 predicts `nematode` on abstract shapes; this deliberately shows a real model response rather than advertising synthetic-scene accuracy. Neither image establishes general explanation faithfulness. The published runs identify clean implementation commit `4920d3363a6235537aeb9bb43cddefbf9640759a` and its source digest; exact observations remain preserved.
