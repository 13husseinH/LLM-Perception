# Architecture

Status: accepted design; M0 establishes tooling, M1 implements reproducible classifier runs, and M2 adds synthetic multimodal evidence experiments. This living document distinguishes current behavior, approved target design, and deferred options. Significant changes follow [ADRs](decisions/README.md) and [AGENTS.md](../AGENTS.md).

## Purpose and boundaries

XAI-Vision measures model behavior under controlled visual interventions and produces inspectable reproducible results. It supports classifier and generative outputs without conflating them, shares one engine between CLI/API, preserves observations, and supports affordable CPU/mock development.

Initial non-goals: exposing internal reasoning, training models, universal benchmarking, general chat, video/audio, unrestricted multi-turn interaction, distributed execution, multi-tenancy, and public paid inference. No direct VLMEvalKit runtime dependency.

## Current application

`frontend/src/App.jsx` calls `GET /models` and multipart `POST /analyze`. `backend/service.py` is now a compatibility payload adapter over the installed `src/xai_vision` engine. The `xai-vision run` CLI invokes the same engine through the artifact runner. No scientific logic lives in the frontend or HTTP transport.

M1 implements `contracts.py` (versioned Pydantic records), `adapters.py` (lazy capability registry, mock and torchvision classifiers), `imaging.py` (RGB/model-view geometry and pixel fills), `engine.py` (one original inference plus sequential interventions), `metrics.py` (signed fixed-target delta), `reporting.py` (coverage-mean visualization/CSV), `storage.py` (atomic portable artifacts), and `cli.py`. Modules remain small files until growth justifies subpackages. See [M1 experiments](m1-experiments.md) for exact interfaces, formats and compatibility changes.

Torch/torchvision are the optional `classifiers` extra. CPU float32 is the supported execution profile. API caching is limited to two local model instances; experiment observations are not cached. No batching is introduced: sequential execution bounds memory and makes call counts unambiguous. The separate M5 museum runner persists its observations in SQLite. See the [benchmark guide](m5-benchmark.md).

M2 adds `generative_contracts.py`, `generative_adapters.py`, `scenes.py`, `generative_metrics.py`, and `multimodal.py`. The latter is the generative orchestration strategy, sharing atomic storage, source identity and the CLI with M1. It accepts a provider-independent adapter; the scientific code never imports a provider SDK. The optional `multimodal` extra contains the official OpenAI SDK, used by explicit OpenAI, Groq-compatible and Gemini-compatible profiles. Normalized answers and operational failures remain disjoint. The 24-scene protocol, bounded policies and artifact formats are documented in [M2 experiments](m2-experiments.md); [ADR 0006](decisions/0006-multimodal-pilot.md) records the provider/pilot choice.

M3 adds `perturbations.py` for explicit binary support and `controlled_scenes.py` for the separately versioned controlled protocol. Native Anthropic transport is an optional `anthropic` extra. The common executor remains provider-independent. M3 reports retain evidence status, uncertain answerability, support artifacts and area strata; see [M3 experiments](m3-experiments.md) and [ADR 0007](decisions/0007-controlled-evidence.md). Live comparison status is separate from implementation in [M3 validation](m3-validation.md).

M8 adds `answer_parsing.py`, a pure, versioned parser (`leading-answer-1.0`) for the [M8 protocol](m8-protocol.md). It reads one returned response, never the condition, and doesn't replace `generative_metrics.normalize`. The strict `bounded-token-1.0` parser stays the one recorded in M5 and M7 journals.

The `benchmark` command takes `--max-completion-tokens` and `--timeout-seconds`. Both are recorded in the journal's run settings, so a run can't resume with different values; the defaults keep the M5/M7 settings. The M8 run is driven by `scripts/supervise_m8.py`, which admits one request at a time through the CLI and applies the protocol's stop rules from the committed journal. `scripts/analyze_m8.py` computes the pre-registered estimates offline from the journals.

M9 adds versioned prompts to `benchmark.py`. `--prompt-version answer-first-1.0` keeps the manifest question and replaces its answer instructions, for the approved [M9 protocol](m9-protocol.md). A versioned prompt is recorded in the plan's protocol, so its cases get their own identifiers and a journal can't resume under another prompt. Without the flag, plans are byte-for-byte those of M5 to M8.

The `benchmark` command also takes `--interval-seconds` for live providers: between 6 and 60, defaulting to 6, and recorded like the timeout. The M9 run is driven by `scripts/supervise_m9.py`, which reuses the M8 supervisor's journal reader, failure classes and preflight. It replays sessions from the committed journal, so the single resume after a resumable stop needs no extra state: the resumed session's deadline, failure window and rate-limit count start at its first attempt. `scripts/analyze_m9.py` reuses the M8 estimates and adds the leading-choice rate and a first-session sensitivity analysis.

## Target system

```mermaid
flowchart TD
    CLI[CLI] --> Engine[Evaluation engine]
    UI[React UI] --> API[FastAPI]
    API --> Engine
    Config[Validated experiment configuration] --> Engine
    Samples[Dataset manifest and annotations] --> Engine
    Engine --> Images[Image preparation and perturbations]
    Images --> Adapters[Model adapters]
    Adapters --> Observations[Typed observations and failures]
    Observations --> Metrics[Versioned metrics]
    Engine --> Store[Run artifacts and execution state]
    Metrics --> Store
    Store --> Reports[Reports and exports]
    Store --> API
```

The engine does not import FastAPI, frontend code, or individual provider SDKs. Transport layers invoke it and never implement alternative scoring. Initial execution may be synchronous with bounded concurrency; durable jobs arrive only when needed.

| Component | Responsibility |
| --- | --- |
| Contracts/config | Validated records, configuration and schema versions |
| Engine | Plan, condition/request orchestration, status and metric scheduling |
| Adapters | Model preparation, capabilities, inference, response/error translation |
| Imaging | Safe decoding, canonical images, geometry, masks and perturbations |
| Datasets | Provenance, annotations, manifests and loaders |
| Metrics | Pure calculations over observations and annotations |
| Storage | Atomic artifacts, identity, later transactional execution state |
| Reporting | Readable views and privacy-aware exports |
| API | Transport validation, safe errors and local job lifecycle |
| Frontend | Configuration, progress, inspection and comparisons |
| CLI | Reproducible noninteractive validation/execution |

## Contracts and model integration

| Record | Essential information |
| --- | --- |
| Sample | Stable ID, image/hash, task/question, answers, evidence and provenance |
| Condition | Source sample, intervention/version/parameters/seed, support mask, condition answerability and expected answer |
| ModelSpec | Adapter/provider/exact model ID, capabilities, requested settings |
| ModelRequest | Content, effective settings, request fingerprint, observation identity |
| ClassifierResponse | Label mapping, probabilities accessible by fixed target, optional logits, metadata |
| GenerativeResponse | Raw returned content, finish status, usage, metadata |
| NormalizedAnswer | Substantive answer, epistemic abstention, invalid output or distinct refusal category |
| RequestFailure | Cause, attempts, retryability, safe diagnostics and uncertain-completion flag |
| RunManifest | Schema/config versions, dataset/code identity, environment, times and policy |
| MetricResult | ID/version, value, numerator/denominator, population, exclusions and uncertainty |

Use a discriminated union for classifier/generative responses. Raw and normalized records are separate. Empty, truncated, refused, invalid, abstained, and operationally failed outcomes remain distinguishable. Do not manufacture a universal confidence field.

Conceptual adapter operations are `describe()`, `validate(request/config)`, `infer(request)`, and `close()`. Exact signatures are resolved in M1. Capabilities cover modalities, image count/formats/limits, text-only support, structured output, probabilities/logprobs, generation controls, and execution constraints.

A small registry maps explicit IDs to factories/metadata, rejects duplicate IDs, and lazily imports extras. Do not infer support from names or silently discard unsupported options/images. Official SDK adapters preserve provider semantics. OpenAI-compatible transport is independently tested, not presumed identical.

Versioned task protocols own prompts. Adapters handle wire formats. A semantic prompt change becomes a recorded protocol variant.

## Image preparation and perturbations

1. Bound uploaded bytes and decoded resource usage.
2. Decode allowed formats; apply documented EXIF orientation and color policy; reject unsupported multi-frame behavior.
3. Preserve canonical image dimensions/hash.
4. Apply declared geometry and intervention.
5. Apply model-specific preprocessing.
6. Record supplied/model-view images and coordinate mappings where observable.

Pixel boxes are half-open: `[x1,x2) × [y1,y2)`. Support masks use canonical coordinates unless explicitly declared model-view coordinates. Preserve an identified classifier model-view compatibility mode during migration.

Fill values have explicit domains. Ordinary interventions occur in pixel space before normalization; legacy normalized baselines are named and converted explicitly. Record actual changed-pixel support. Provider-internal crops may be unknown: record supplied images/settings without claiming knowledge of hidden transformations.

## Datasets, protocols, and configuration

Dataset identity is not its display alias or filename. Manifests record source/version, stable IDs, hashes, rights, selection/splits, answers, evidence and answerability. Task protocols specify prompts, allowed answers, normalization, conditions, metrics and comparison constraints. Keep ground truth out of inference payloads unless intentionally part of the task.

Use versioned declarative JSON initially. Reject unknown fields, invalid ranges, executable configuration, and arbitrary import paths. Record resolved defaults. Separate scientific settings from operational timeouts/retries/concurrency/budgets. Resolve secrets only at entry points and never persist them.

Loaders validate rather than execute data. Synthetic fixtures test machinery; real data is needed for empirical usefulness.

## Execution flow

1. Validate schemas, integrity, capabilities, safe paths and resource policy.
2. Resolve configuration and deterministic execution plan.
3. Estimate requests/cost bounds where available.
4. Prepare images and conditions; resolve resume/cache policy.
5. Execute bounded requests and record attempts/outcomes.
6. Persist observations before deriving metrics.
7. Normalize/score using recorded versions and report coverage/limitations.

## Artifacts, state, caching, and compatibility

M1 introduces JSON manifests, JSONL observations, image/mask artifacts, stable IDs, and atomic completed-file replacement. M5 introduces local SQLite for transactional run/request state and indexes. Portable artifacts must support independent metric recomputation; avoid two independently writable scientific sources of truth.

Version schemas explicitly. Reject unknown major versions. Migrations preserve originals and produce explicit transformed artifacts. Metric versions and package versions are separate.

Distinguish request fingerprint (effective inputs/settings), observation identity (run/sample/condition/replicate), and execution attempts (retries). Cache identity includes image bytes/hashes, adapter/version, safe endpoint identity, exact model ID, preprocessing, prompt, parameters and relevant protocol versions. Display aliases are not identities.

Resume reuses the same observation; fresh repetitions create new observations. A cached answer cannot masquerade as independent replication. Transient failures are not successful cache entries. Record uncertain remote completion; exactly-once execution is not guaranteed without provider support.

The local dashboard API reads checksummed M5 snapshots. Its single-worker job controller drives the same museum runner with fixture adapters. Jobs move from queued to running and finish as finished, cancelled or failed. Cancellation is cooperative. A restart exposes an abandoned job as interrupted. Durable request states are pending, claimed, responded, failed and uncertain. Scientific answer status is separate. A finished run can include operational failures and a returned response can be parser-invalid.

React components handle the library, inspector, comparison and jobs in the existing JSX toolchain. The API owns validation, compatibility and report projection. The browser displays returned evidence and requests downloads. Raw text comes from an optional matching local journal and is excluded from downloads. [Run API and dashboard guide](m6-dashboard.md)

## Metrics and comparisons

Metrics consume stored contracts/annotations, never provider clients. Define population, denominator, missing-data rules, task validity, and version. Recompute without new inference.

Comparison validation checks subset, conditions, prompts, normalization, effective settings, preprocessing policy and metric version. Incompatible runs may be inspected side by side but must not silently become a fair ranking. See [methodology](methodology.md).

## API and frontend

Preserve `/models` and `/analyze` through compatibility wrappers. Use `/api/v1` for new experiment endpoints when introduced; URL versioning does not replace scientific protocol versions.

Do not block an async server event loop with model work. Use bounded execution; later isolation need not imply distributed queues. The frontend holds no provider secrets, treats model text as untrusted, and does not compute independent scientific metrics.

## Errors, retries, and security

Classify configuration/input, authentication/permission, rate-limit, transient transport/provider, invalid-response, and resource errors. Retry eligible failures only, with bounded attempts, jitter/delay, deadlines and Retry-After support. Coordinate SDK/engine retries to avoid multiplied attempts.

Budgets include retries and in-flight reservations where needed. Unknown pricing/usage is unknown, not zero. Public errors are safe; internal records retain redacted useful diagnostics, never credentials or authentication headers.

Image processing is an untrusted-input boundary; providers are an external data-transmission boundary; artifacts may be private. Restrict paths, sizes, frames, concurrency, duration and response size. No arbitrary URLs, unsafe deserialization, executable plugins or remote model code by default. TLS stays verified.

Raw local preservation is not publication permission. Exports deliberately select/redact data and record omissions. Repository privacy does not authorize committing sensitive experiments. Security tooling should remain usable without paid private-repository features.

## Extensibility and structure

- Model: adapter, capabilities, factory and contract tests.
- Perturbation: parameter schema, implementation and support invariants.
- Metric: definition/version, implementation and known-outcome tests.
- Benchmark: manifest/loader, rights/provenance, protocol and fixture.
- Report: existing artifacts, no duplicate evaluation engine.

Eventual layout (create components when needed):

```text
src/xai_vision/
    contracts.py
    config.py
    engine.py
    cli.py
    adapters/
    imaging/
    datasets/
    metrics/
    storage/
    reporting/
    api/
frontend/
tests/{unit,contracts,integration,fixtures,e2e}/
examples/
docs/{architecture.md,methodology.md,decisions/}
```

## Deployment and reference lessons

Accepted: shared engine, local-first CPU development, optional integrations, typed outcomes and versioned portable evidence. Deferred: embedded VLMs, Docker details, public hosting, remote databases, distributed workers and authentication. A public release means usable code/docs/evidence, not unrestricted hosted inference.

VLMEvalKit engineering review used commit `68f427dda3424bbc68b77d6982d75d30642a3b5f`. Patterns are references, not imported implementations:

| Reference path | Decision / destination |
| --- | --- |
| docs/en/Development.md | Adapt concrete extension guides into CONTRIBUTING as interfaces arrive |
| docs/en/ConfigSystem.md | Adopt logical identity separate from output alias; M1/M5 |
| api/adapters/base.py (under vlmeval/) | Adapt small registry/hooks; avoid broad api/__init__.py imports; M1–M3 |
| .pre-commit-config.yaml and setup.cfg | Avoid conflicting 120/99-column settings and broad exclusions; one Ruff authority in M0 |
| .github/workflows/lint.yml | Adapt shared local/CI checks, replace tag pins/unlocked installs; M0 |
| .github/workflows/pr-run-test.yml | Defer specialized GPU infrastructure; use explicit live-validation jobs/runs |
| .github/scripts/mock_chat_api.py and run_mock_api_tests.sh | Adapt local mock HTTP regression testing; M2 |
| .github/scripts/compare_dirs.py | Adapt semantic artifact comparisons by stable IDs; M1/M5 |
| .github/scripts/assert_score.py | Avoid tool errors returning success; justify numerical tolerances |
| tests/test_inference_api.py | Adopt abrupt-exit/recovery scenarios when machinery exists; M5/M6 |
| tests/test_litellm_api.py | Adapt contract cases; avoid coupled imports requiring module stubs |
| .gitignore | Avoid ignoring /tests/ and all JSON; precise generated paths in M0 |
| vlmeval/dataset/utils/repeat.py and docs/en/PassK.md | Adopt explicit sample/replicate IDs; do not average arbitrary numeric metrics |
| vlmeval/inference_api.py | Adapt explicit states; keep immutable configuration separate from runtime state |
| vlmeval/dataset/utils/judge_cache.py | Adapt atomic write/flush/replace; avoid pickle exchange files |
| vlmeval/api/base.py | Avoid broad retries, failure strings as answers, and silent input reduction |
| vlmeval/__init__.py | Avoid import-time environment overwrite and unverified HTTPS context |
| README.md, setup.py, vlmeval/__init__.py, tags | Adapt compatibility/citation guidance; avoid inconsistent version sources |
| docs/ and .github/ inventory | Defer Sphinx/translations; add a small PR template (none found in reviewed checkout) |

The reference package's broad dependencies and model-specific compatibility requirements support optional/isolated integrations. Its goals/non-goals reinforce protocol transparency rather than promising exact reproduction of every original benchmark. Academic citations and license notices serve different obligations. Reuse follows ADR 0001 and file-level provenance review.
