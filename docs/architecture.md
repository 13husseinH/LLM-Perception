# Architecture

XAI-Vision is a Python package with a command line, a small FastAPI backend and a React frontend. The package holds all the scientific logic. The backend and frontend display and transport its results.

```mermaid
flowchart TD
    CLI[Command line] --> Classifier[Classifier engine]
    CLI --> Synthetic[Synthetic experiments]
    CLI --> Benchmark[Museum benchmark runner]
    UI[React frontend] --> API[FastAPI backend]
    API --> Classifier
    API -->|offline fixture jobs| Benchmark
    Synthetic --> Adapters[Generative model adapters]
    Benchmark --> Adapters
    Classifier --> Files[Run folder]
    Synthetic --> Files
    Benchmark --> Journal[(SQLite journal)]
    Journal --> Exports[Checksummed exports]
    Exports --> API
```

## Components

| Part | Modules in `src/xai_vision` | Role |
| --- | --- | --- |
| Classifier tests | `engine`, `adapters`, `imaging`, `metrics`, `reporting` | Mask regions of an image and measure the change in the predicted class's probability |
| Synthetic experiments | `multimodal`, `scenes`, `controlled_scenes`, `perturbations` | Generate scenes, apply controlled changes and question a multimodal model |
| Museum benchmark | `benchmark`, `benchmark_runner`, `benchmark_state`, `benchmark_report` | Load the frozen photographs, run or resume requests, export and compare runs |
| Model access | `generative_adapters`, `generative_contracts` | Send requests to a provider and return typed responses or failures |
| Scoring | `generative_metrics`, `answer_parsing`, `reliability`, `annotated_metrics` | Parse replies and calculate versioned metrics from saved records |
| Shared records | `contracts`, `storage` | Validated data types, checksums and atomic file writes |
| Reports | `reliability_report`, `dashboard_report` | Build offline reports and dashboard downloads |

`cli` exposes these as `xai-vision` commands. `backend/` serves the classifier page, through `/models` and `/analyze`, and the dashboard API under `/api/v1`. The dashboard reads exported runs and can start offline fixture jobs. It can't start a live provider run.

The live M7, M8 and M9 runs were driven by `scripts/supervise_m*.py`. Each admits one request at a time and applies its protocol's stop rules. `scripts/analyze_m*.py` computes the published estimates from the saved journals.

## Design rules

- **Classifiers and generative models stay separate.** A classifier returns probabilities for fixed classes. A generative model returns text. They use different record types, with no shared "confidence" field.
- **A failed request is never an answer.** Answers, abstentions, refusals, invalid or truncated replies and operational failures are distinct outcomes.
- **Observations come before metrics.** Responses are saved first, and metrics are calculated from the saved records, so they can be recomputed without calling a model.
- **Meaning is versioned.** Datasets, prompts, parsers and metrics carry versions. A changed prompt gets new case identifiers, and a journal can't resume under different settings.
- **Providers are optional.** SDKs are installed as extras and imported only when used. Scientific code never imports a provider SDK.
- **External use is explicit.** Live runs need a confirmed free tier or an approved budget. Having a key is not enough.

The [decision records](decisions/README.md) explain the main choices.

## Images and perturbations

Uploaded images are limited in size, decoded as single-frame JPEG or PNG, rotated according to EXIF and converted to RGB. Pixel boxes are half-open: `[x1,x2) × [y1,y2)`. Perturbations are applied to pixel values before model normalization, and the pixels that actually changed are recorded.

Classifier boxes use the model's resized and cropped view. Synthetic masks use the original image's coordinates. A provider may resize or crop an image internally, so XAI-Vision records what was sent and makes no claim about what the model received.

## Runs, journals and recovery

Classifier and synthetic runs write a new folder containing the configuration, inputs, observations, metrics and a report. They can't be resumed.

The museum benchmark uses one SQLite journal per run:

1. The full request plan is saved before the first request.
2. Each case is claimed before it is sent, and its response or failure is saved afterwards.
3. After an interruption, pending cases can run. A case that was claimed but not finished is marked uncertain and is never resent, because the provider may already have processed it.

`benchmark-export` turns a journal into JSON and CSV files with checksums. Raw replies stay in the journal. `benchmark-compare` checks that two exports used the same cases, labels and settings before it calculates a paired difference.

The synthetic runner can retry rate limits and server errors within fixed limits. The benchmark runner makes one attempt per case. SDK retries are turned off in both.

## Security boundaries

The backend is a local, single-worker development service. [SECURITY.md](../SECURITY.md) covers its limits. Keys are read from the environment when a command runs, and are never written to run files. The project doesn't fetch image URLs supplied by users or load remote model code.

## Out of scope

Training models, exposing internal reasoning, hosting public inference, distributed execution, and video or audio input.

## Related work

[VLMEvalKit](https://github.com/open-compass/VLMEvalKit) was reviewed as an engineering reference. XAI-Vision doesn't depend on it or copy its source.
