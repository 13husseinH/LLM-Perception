# Architecture

XAI-Vision has a Python package, a FastAPI backend and a React frontend. All scoring happens in the package.

```mermaid
flowchart TD
    CLI[Command line] --> Classifier[Classifier engine]
    CLI --> Synthetic[Synthetic experiments]
    CLI --> Benchmark[Museum benchmark]
    UI[React frontend] --> API[FastAPI backend]
    API --> Classifier
    API -->|offline test jobs| Benchmark
    Synthetic --> Adapters[Model adapters]
    Benchmark --> Adapters
    Classifier --> Files[Run folder]
    Synthetic --> Files
    Benchmark --> Journal[(SQLite journal)]
    Journal --> Exports[Exports]
    Exports --> API
```

## Modules

| Part | Modules in `src/xai_vision` |
| --- | --- |
| Classifier tests | `engine`, `adapters`, `imaging`, `metrics`, `reporting` |
| Synthetic experiments | `multimodal`, `scenes`, `controlled_scenes`, `perturbations` |
| Museum benchmark | `benchmark`, `benchmark_runner`, `benchmark_state`, `benchmark_report` |
| Model access | `generative_adapters`, `generative_contracts` |
| Scoring | `generative_metrics`, `answer_parsing`, `reliability`, `annotated_metrics` |
| Shared records and reports | `contracts`, `storage`, `reliability_report`, `dashboard_report` |

The live M7, M8 and M9 runs also used `scripts/supervise_m*.py`, which enforce the stop rules, and `scripts/analyze_m*.py`, which calculate the results.

## Design

- **Failures are not answers.** Answers, abstentions, invalid replies and failed requests are separate outcomes.
- **Replies are saved before scoring.** Metrics can be recalculated without calling a model.
- **Datasets, prompts, parsers and metrics have versions.** A benchmark run can't resume with different settings.
- **Providers are optional.** Their SDKs load only when used.

## Saving and resuming

Classifier and synthetic runs write a new folder and can't be resumed.

The museum benchmark saves its full request plan before starting, then records each request in SQLite. A resumed run sends only the requests that were never started. A request interrupted partway is marked uncertain and is not resent, because the provider may have processed it.

The [decision records](decisions/README.md) explain the main choices.
