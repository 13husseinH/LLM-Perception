<p align="center"><img src="docs/assets/banner.svg" alt="XAI-Vision ? Test the evidence. Inspect the change." width="100%" /></p>

<p align="center">
  <a href="https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml"><img src="https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-63dfc0" alt="MIT license" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12-3776AB" alt="Python 3.12" /></a>
  <a href="frontend/package.json"><img src="https://img.shields.io/badge/Node-22-43853D" alt="Node 22" /></a>
</p>

**Reproducible visual interventions. Inspectable model responses.** XAI-Vision tests how image classifiers respond when regions of their input change. Use the same evaluation engine from a local web interface or a reproducible CLI experiment.

It measures observable sensitivity?not internal reasoning or causal proof. The longer-term goal is controlled visual-evidence testing and reliability diagnostics for vision and multimodal models.

## See what changes

![Actual M1 experiment: generated source, known-dependency mock, and ResNet18 signed region heatmaps](docs/assets/demo/comparison.png)

Actual M1 outputs, not illustrative scores. Each model was evaluated on 18 region interventions. **Blue means masking increased the original-class probability; red means it decreased.** Overlapping regions are averaged on a fixed scale, with no smoothing or per-image contrast enhancement.

The deterministic mock depends only on left-half red intensity. ResNet18 predicts *nematode* on this abstract scene?a useful reminder that sensitivity is not accuracy. The mock uses the original view; ResNet18 resizes and crops it. [Inspect the recorded evidence](docs/m1-experiments.md#readme-evidence), [ResNet region table](docs/assets/demo/classifier-demo-regions.csv), or [mock region table](docs/assets/demo/mock-demo-regions.csv).

## What works today

- **One engine, two entry points:** installed CLI and FastAPI/React viewer.
- **Correct classifier semantics:** fixed original target, signed probability changes, prediction flips and explicit pixel-space fills.
- **Reproducible local runs:** seeded interventions, source checksums, exact input pixels, raw logits/probabilities, configuration and environment metadata.
- **Inspectable results:** coverage-aware signed heatmaps, region CSVs and versioned JSON/JSONL artifacts.
- **Affordable development:** deterministic mock, offline tests, optional CPU ResNet18/MobileNet V3 Small integration.

```mermaid
flowchart LR
    A[Image + configuration] --> B[Recorded model view]
    B --> C[Original + seeded interventions]
    C --> D[Classifier responses]
    D --> E[Signed metrics + raw artifacts]
    E --> F[CLI reports / Web viewer]
```

## Quick start

Requires **Python 3.12** and **uv 0.13.10**. Node 22.12+ within Node 22 is needed only for the web UI.

```text
uv sync --locked --group dev --extra classifiers
uv run --locked xai-vision generate --output data/demo
uv run --locked --extra classifiers xai-vision run --config examples/classifier.json
```

Inspect `results/classifier-demo/`. First use may download official pretrained weights; images remain local. For a no-download experiment, use `examples/mock.json` instead. Outputs are never silently overwritten: use a new output directory for another run.

On Windows, if Application Control blocks a generated console launcher, use the equivalent `uv run --locked --extra classifiers python -m xai_vision.cli ...`.

For the web viewer, start the backend and frontend in separate terminals:

```text
uv run --locked --extra classifiers uvicorn backend.main:app --host 127.0.0.1 --port 8000 --limit-concurrency 8
```

```text
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Windows PowerShell users can use `npm.cmd`. Accepts single-frame JPEG/PNG within [resource limits](SECURITY.md). This is a local development application, not a hardened public inference service.

## Scope and contributing

M1 implements classifier experiments. Generative providers, matched evidence controls, benchmark comparisons, durable resume and a comparison dashboard are **planned**, not advertised as available. Heatmaps summarize tested regions; masking artifacts, different region sizes and model errors limit their interpretation.

[Development setup and checks](CONTRIBUTING.md) ? [Experiment guide](docs/m1-experiments.md) ? [Methodology](docs/methodology.md) ? [Architecture](docs/architecture.md) ? [Roadmap](ROADMAP.md) ? [M1 validation](docs/m1-validation.md)

MIT licensed. VLMEvalKit is a read-only architectural reference, not a runtime dependency or fork. Model and dataset rights are separate from source licensing. CI badges/logs for a private repository may require sign-in.
