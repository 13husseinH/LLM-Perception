<p align="center"><img src="docs/assets/banner.svg" alt="XAI-Vision ? Test the evidence. Inspect the change." width="100%" /></p>

<p align="center">
  <a href="https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml"><img src="https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-63dfc0" alt="MIT license" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12-3776AB" alt="Python 3.12" /></a>
  <a href="frontend/package.json"><img src="https://img.shields.io/badge/Node-22-43853D" alt="Node 22" /></a>
</p>

**Reproducible visual interventions. Inspectable model responses.** XAI-Vision tests classifier sensitivity and generated answers under controlled visual conditions. Run local classifier analysis in the web viewer or reproducible classifier and multimodal experiments from the CLI.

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
- **Multimodal evidence experiments:** 24 balanced synthetic scenes, exact condition annotations, bounded answers, distinct abstentions/failures, fresh repetitions and offline metric recomputation. [M2 experiment guide](docs/m2-experiments.md).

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

## Test multimodal evidence

```text
uv run --locked python -m xai_vision.cli multimodal --output results/m2-mock
```

Open `results/m2-mock/report.html` to inspect original, relevant-removal, equal-area irrelevant, image-free and counterfactual conditions. The default is a transparent pixel-reading fixture: **no external calls, credentials or model downloads**. Primary results and fresh repeats are reported separately, with explicit denominators and operational coverage.

Optional OpenAI, Groq and Gemini profiles require the `multimodal` extra and explicit external-transmission/budget settings. [Provider setup and limits](docs/m2-experiments.md#external-providers) · [Actual validation evidence](docs/m2-validation.md). Mock correctness establishes pipeline behavior; it is not a model-quality claim.

![Recorded Gemini pilot: controlled inputs and the unsupported image-free answer](docs/assets/m2/gemini/conditions.png)

In the recorded Gemini pilot, all **36 answerable primary cases were correct**, yet the model answered without evidence in **12 of 24 unanswerable cases**—all image-free inputs. All 60 primary requests returned responses. The repeated subset had one timeout, retained alongside a separate successful follow-up; Groq's independent run had eight quota failures. [Inspect outcomes, denominators and limitations](docs/m2-validation.md). These tiny synthetic experiments do not establish real-world reliability or a model ranking.

## Controlled perturbations (M3)

Run `uv run --locked python -m xai_vision.cli multimodal --config examples/m3-mock.json` for region/segmentation masks, two matched control areas, blur, noise and counterfactuals. Inspect `results/m3-mock/report.html` for evidence status, changed support and area strata. [Experiment guide](docs/m3-experiments.md) / [Model support matrix](docs/model-support.md).

## Scope and contributing

M4 adds offline reliability reports with metric denominators, operational failures, eligible pair counts and source-image bootstrap intervals. The [M4 validation report](docs/m4-validation.md) includes a reproducible command and the results for the published [M3 provider comparison](docs/m3-validation.md).

M5 adds a frozen benchmark of 50 CC0 museum photographs, transactional SQLite resume and portable JSON/CSV results. [Run the museum benchmark](docs/m5-benchmark.md).

Open the local dashboard at `/dashboard` to inspect an image beside its control, filter failures, compare saved runs, and download JSON, CSV or HTML. Both recorded M5 runs are included. [Dashboard setup and walkthrough](docs/m6-dashboard.md)

[Development setup and checks](CONTRIBUTING.md) ? [Experiment guide](docs/m1-experiments.md) ? [Methodology](docs/methodology.md) ? [Architecture](docs/architecture.md) ? [Roadmap](ROADMAP.md) ? [M1 validation](docs/m1-validation.md)

MIT licensed. VLMEvalKit is a read-only architectural reference, not a runtime dependency or fork. Model and dataset rights are separate from source licensing. CI badges/logs for a private repository may require sign-in.
