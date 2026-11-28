# M0 validation and baseline

Recorded on 2026-11-27 on Windows x86-64. This is engineering/runtime evidence, not a benchmark or proof of explanation faithfulness. CI and delivery state are tracked in [ROADMAP.md](../ROADMAP.md); do not infer passing remote checks from local results.

## Baseline and compatibility

Before modernization, the existing application was exercised with CPython 3.12.16, torch 2.7.1+cpu, torchvision 0.22.1+cpu, Pillow 11.2.1, FastAPI 0.115.12 and Uvicorn 0.34.0. The original frontend installed and built with Vite 5.4.21. `/models` returned both model IDs; invalid image bytes returned 400; both models returned valid analysis responses.

The generated smoke image is a white RGB 320x240 canvas with a red rectangle at (40,40,160,180). Grid size 2 produces 13 regions and the default top-five selection. It has no asserted semantic ground truth: the predicted label below only checks migration consistency.

| Model / official weights | Baseline top class / probability | Modernized top class / probability |
| --- | --- | --- |
| ResNet18 / IMAGENET1K_V1 (`resnet18-f37072fd.pth`) | envelope / 0.0453218594 | envelope / 0.0453218855 |
| MobileNet V3 Small / IMAGENET1K_V1 (`mobilenet_v3_small-047dcff4.pth`) | envelope / 0.0873808637 | envelope / 0.0873807445 |

The final smoke used actual loopback Uvicorn/Vite processes, HTTP `/models` and frontend responses (200), invalid image rejection (400), and both real pretrained analyses (200, 13 regions). Checkpoints came from the official PyTorch host and remain ignored locally. Small floating-point changes after updating PyTorch are expected; no cross-platform exact-score promise is made. The reproducible opt-in command is in CONTRIBUTING.md and `scripts/smoke_runtime.py`.

Intentional API corrections: accept only single-frame JPEG/PNG; enforce 10 MiB upload, 11 MiB whole-body, 20-million-pixel and 8192-side limits; reject invalid/unsupported numeric/model/fill settings; return 503 on concurrent analysis. Successful response fields and existing UI remain compatible. Inference runs in a worker thread with a per-process lock, keeping `/models` responsive. This remains a loopback, single-worker development service.

## Locked environment and local checks

Final local environment: CPython 3.12.16, uv 0.13.10, Node 22.23.4, npm 10.9.9, torch 2.14.1+cpu, torchvision 0.29.1+cpu, Pillow 13.0.0, FastAPI 0.165.0, Uvicorn 0.54.0, React 18.3, Vite 8.4.0. Exact direct/transitive versions live in uv.lock and frontend/package-lock.json. Python stays in the current flat layout until M1.

- Locked Python sync, Ruff lint/format and mypy: passed; mypy checks 12 application files.
- pytest: 26 passed; all 393 application statements and 68 branches covered (100%). Coverage floor 85%, with no application-file exclusions. Tests include fixed original-class scoring after a class switch, nondivisible masks/immutability, API validation/resource limits, concurrency and service output.
- Frontend: clean `npm ci`, ESLint, Prettier, 7 Vitest/React Testing Library tests and production build. App coverage: 100% statements/lines/functions, 96.42% branches. Tests exercise loading, success, errors, controls and image URL cleanup. No browser E2E claim.
- Standard tests use tiny models/generated images and mock network responses; no credentials, paid requests, GPU or pretrained downloads.
- Gitleaks history scan: 23 pre-M0 commits, approximately 27 MB scanned, no leaks. Staged Gitleaks, YAML, whitespace, merge-marker and Ruff hooks passed; Markdown links and staged whitespace checks passed. The YAML hook uses the same upstream module through Python because its generated executable launcher was blocked by local Windows Application Control; no policy settings were changed.
- 2,257 previously tracked node_modules files removed from the index; local dependencies preserved. Environments, checkpoints, caches, private results and build outputs are ignored.

## Dependency and security review

The original npm audit reported eight vulnerable packages. After compatible tooling upgrades, npm audit reports zero. Python review prompted updates to Pillow and the matched official torch/torchvision pair. The final pip-audit reports no known vulnerabilities in auditable installed packages. Its JSON explicitly skips `+cpu` versions, so a separate audit of upstream `torch==2.14.1` and `torchvision==0.29.1` was run with `--no-deps --disable-pip`: no known vulnerabilities. This closes an advisory matching gap, not a guarantee that binaries contain no vulnerabilities. No untrusted checkpoint or remote model code was executed.

For future updates, inspect audit skips. Audit the matching base release for CPU wheels using a temporary requirements file and `pip-audit --requirement <file> --no-deps --disable-pip`; retain the installed-environment audit for transitive packages. Do not claim a skipped dependency was checked. Advisory results are time-dependent.

Actions and hooks use verified upstream commit pins. CI has read-only repository permissions, locked installs, bounded jobs and concurrency cancellation. One redacted Gitleaks history job is used, without the commercial Action. Repository privacy was verified; account-plan entitlements were not. SECURITY.md recommends available protections without changing settings or assuming paid services.

## Scientific debt deliberately retained for M1

- Constant/mean/noise fills operate on normalized tensors; normalized noise is clipped to an inappropriate [0,1] domain. M1 must specify pixel-domain interventions and explicit seeds.
- Scoring uses the original predicted class correctly but clips negative deltas to zero. M1 must retain signed effects and distinguish them from legacy positive-only outputs.
- Bounding boxes use tensor coordinates; display transformations and overlapping heatmap aggregation need explicit coverage-aware semantics and scales.
- Occlusion artifacts and distribution shift prevent interpreting these maps as internal reasoning or causal proof. The smoke image is not an accuracy evaluation.
- Original inference is duplicated in service/scoring; defer consolidation to the shared-engine refactor.

Tests characterize valid structural behavior and fixed-target scoring without endorsing those known scientific defects. GPU/CUDA, public deployment, cross-browser E2E, multimodal providers and empirical methodology validation are outside M0.

## Remote validation

[CI run 46088475558](https://github.com/13husseinH/XAI-Vision/actions/runs/46088475558) passed on implementation commit `efe9bd3f93e506842df96a79bb39924f598c4bde`: Python on Ubuntu and Windows, frontend install/lint/format/tests/build, and redacted full-history secret scanning. The initial run exposed a scanner installation error: the upstream Go module retains `github.com/zricethezav/gitleaks/v8` despite its repository rename. The CI command was corrected and the full workflow rerun successfully. No failing check was disabled. Later documentation-only commits have their own CI status; inspect the exact branch head before merging.
