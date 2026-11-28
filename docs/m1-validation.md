# M1 validation

M1 branches from `a794f35`, the merge of M0 PR #2. M0 is merged; M1 delivery and final CI state are recorded separately in ROADMAP.md. These are engineering checks, not a claim of general explanation faithfulness.

## Implemented acceptance criteria

- Installed `src/xai_vision` package and CLI; CLI/API share one engine. Versioned config/sample/model/condition/response/metric/run contracts reject unknown fields and major versions.
- Lazy capability registry, optional torchvision extra, deterministic known-dependency mock. CPU float32 is explicit; unsupported device/dtype fails validation.
- Canonical EXIF/RGB policy, recorded torchvision resize/crop mapping, half-open model-view boxes, independent float pixel interventions, deterministic PCG64 noise and exact source immutability.
- One original inference, signed original-target effects, class flips, coverage-mean heatmaps with a fixed visible scale and no smoothing, and inspectable region CSVs.
- Checksummed generated manifests, atomic files, raw logits/probabilities and exact float inputs, code/environment provenance, failed-run markers and preserved partial observations. No cache or resume claim.
- Existing web entry points retained; compatibility changes and explicit legacy `importance` field documented in [experiment guide](m1-experiments.md).
- Original SVG identity and actual-result README demonstration; no external image rights or new visualization dependencies.

## Local verification

CPython 3.12.16, uv 0.13.10, torch 2.14.1+cpu, torchvision 0.29.1+cpu; Node 22.23.4/npm 10.9.9 on Windows x86-64. Dependencies remain locked.

- 34 Python tests passed; measured 98.83% combined statement/branch coverage over backend and all engine files (85% floor retained). Ruff lint/format and mypy passed (14 source files).
- Tests cover class switching and negative deltas, known relevant/irrelevant dependencies, odd image/grid sizes, dtype/domain/seed invariants, no source mutation, transform equivalence with official torchvision preprocessing, capabilities/missing extras, API/engine agreement, semantic run reproduction, raw artifact hashes, metric recomputation, checksum/path/schema rejection, failed-write cleanup, partial inference failure and CLI error exits.
- Built wheel import and mock CLI experiment passed in a temporary directory outside the checkout using the wheel's package contents. CLI also runs in subprocesses away from repository imports. The wheel packages the engine/CLI; the web application remains a checkout entry point.
- All 7 frontend behavioral tests passed, including signed effects and seed submission. Coverage: 100% statements/lines/functions and 96.42% branches. ESLint, Prettier and production build passed.
- Actual local Uvicorn/Vite smoke: `/models` and frontend returned 200, invalid image returned 400, both official classifiers returned 200 with 13 regions. On the M0 smoke image: ResNet18 `envelope`, probability 0.04532188233533237; MobileNet V3 Small `envelope`, probability 0.08738074924037165. Scoring changes are intentional; original prediction geometry is preserved.

The first local artifact-test attempt encountered sandbox restrictions on pytest's shared temporary/cache directories. Running with required permissions and a workspace cache (`-o cache_dir=.cache/pytest-m1`) passed without warnings; no assertion or coverage threshold was weakened. Windows Application Control blocked the generated CLI executable launcher; the same installed CLI ran through its documented Python module entry point without policy changes.

## Actual demonstration evidence

Generated shape scene, grid size 3, constant black pixel fill, seed 42, 18 regions:

| Model | Original predicted class | Probability | Signed delta range |
| --- | --- | --- | --- |
| Deterministic left-red mock | other | 0.5771304339822307 | -0.133229713322211 to 0 |
| ResNet18 IMAGENET1K_V1 | nematode | 0.11428050211975216 | -0.16476990409642617 to 0.10981025952394573 |

These values came from actual CLI runs. Full compressed evaluation records, run metadata and CSVs are in `docs/assets/demo`; export code only composes existing outputs. The generated scene has no ImageNet accuracy ground truth. The mock confirms a deliberately constructed dependency, while the real model demonstrates the mechanism on a pretrained classifier. Neither establishes benchmark performance, evidence reliability in the wild, calibration or independent explanation faithfulness.

## Limits

No M2/provider work, paid API calls, GPU validation, durable resume, public hosting or browser E2E testing. PNGs are rounded previews; exact float files are the replay source. Atomically written files are not a transactional database; an interrupted process without a final manifest is incomplete. Raw artifact storage grows with conditions and image size. CPU sequential inference intentionally favors bounded execution over throughput.

Required Linux/Windows, frontend, package and secret-scan CI must pass on the delivered branch. See ROADMAP.md and the final verified run rather than assuming local checks establish CI status.

## Verified CI and delivery

[Run 46101522582](https://github.com/13husseinH/XAI-Vision/actions/runs/46101522582) passed all four jobs on `78500bff4c6bc5b31cc018d8aa7a3f691bdb1a9e`: Python/installed-wheel checks on Linux and Windows, frontend checks/build, and full-history secret scanning. The first Windows run caught noncanonical path comparison in the wheel-isolation assertion; both paths now resolve before containment is checked. The assertion remains in place and passed on both platforms. Final documentation commits are checked separately. No failing test was disabled.

Feature branch: `feat/m1-evaluation-core`, based on merged M0/main. No stacked dependency. The current user prompt now authorizes actual PR creation, protected merge and local synchronization; final state is verified through GitHub/Git rather than inferred from the earlier prefilled link. The generated demonstration was rerun from clean implementation commit `4920d33`; original probabilities and all signed-effect ranges matched the earlier runs.

Actual delivery: [PR #8](https://github.com/13husseinH/XAI-Vision/pull/8), opened with the existing `13husseinH` account. Its live state and head checks are authoritative for final merge verification. The user authorized this PR merge specifically; guidelines grant no unconditional future merge permission. Protection inspection returned a private-repository plan limitation; no settings or bypass changes were made.
