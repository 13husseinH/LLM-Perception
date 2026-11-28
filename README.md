# XAI-Vision

[![CI](https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml/badge.svg)](https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml)

A local image-classifier occlusion viewer, evolving toward reproducible visual-evidence testing and reliability diagnostics. It measures output changes under masking; it does **not** reveal internal reasoning or prove causal explanations.

## Implemented

- ResNet18 and MobileNet V3 Small using official torchvision ImageNet weights.
- Grid, corner, border and center masking; constant, mean and legacy noise fills.
- Original-predicted-class probability-drop ranking and PIL overlays.
- FastAPI upload API and React/Vite results viewer.
- Locked CPU Python/npm environments, typed application code, offline tests, lint/format checks, CI and secret scanning.

## Run

Requires CPython 3.12, Node 22.12+ within Node 22, and uv 0.13.10.

```text
uv sync --locked --group dev
uv run --locked uvicorn backend.main:app --host 127.0.0.1 --port 8000 --limit-concurrency 8
```

In another terminal:

```text
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Windows users may use `npm.cmd`. First inference downloads official weights; images are processed locally. Use single-frame JPEG/PNG within the [documented resource limits](SECURITY.md). This is not a public hosted service.

See [CONTRIBUTING.md](CONTRIBUTING.md) for checks, hook installation, configuration and the opt-in real-model smoke command. [M0 validation](docs/m0-validation.md) records actual results. The private repository's CI badge/logs may require sign-in; badge presence is not evidence that an unrun commit passed.

## Interpretation and known limitations

Current importance is `max(0, p(original class | original image) - p(original class | masked image))`. Masking uses the normalized model-view tensor: zero is ImageNet mean color, not black. Negative changes are clipped. Legacy noise clipping is scientifically inconsistent with this domain; overlapping, blurred, per-image-scaled heatmaps are exploratory displays, not pixel-level causal attribution. Region sizes differ and controls are absent. These corrections are explicitly assigned to M1; see [methodology](docs/methodology.md).

## Planned, not implemented

A shared evaluation engine/CLI, provider adapters, controlled evidence interventions, condition-specific answerability, reliability metrics, reproducible datasets/results and a comparison dashboard. Read [ROADMAP.md](ROADMAP.md), [architecture](docs/architecture.md), and [accepted decisions](docs/decisions/README.md). No paid provider calls are part of normal development or CI.

MIT licensed. The sibling VLMEvalKit checkout is a read-only architectural reference, not a runtime dependency or fork. Dataset/model rights are separate from source licensing.
