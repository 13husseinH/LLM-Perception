# Contributing to XAI-Vision

XAI-Vision develops reproducible visual-evidence tests. Read [AGENTS.md](AGENTS.md), [ROADMAP.md](ROADMAP.md), [architecture](docs/architecture.md), and [methodology](docs/methodology.md) before changing scientific behavior. These are living documents; update the document that owns a behavior rather than duplicating policy.

## Availability and supported targets

This documentation phase does not implement M0 tooling. Current code has `requirements.txt`, the `backend.main:app` entry point, and frontend `dev`, `build`, and `preview` scripts. It has no configured project lint/type/test commands or experiment CLI.

After M0, planned tools are pyproject/uv.lock, Ruff, mypy, pytest/coverage, pre-commit/Gitleaks, and frontend lint/format/test scripts. After M1, an installable `xai_vision` package and CLI are planned. Do not describe planned commands as available or verified.

Initial development targets are CPython 3.12 and Node.js 22 on Windows/Linux. M0 must verify compatible patch versions and record the tested versions. Other versions/platforms are not verified. Use CPU PyTorch for routine tests; CUDA is optional and needs a matched torch/torchvision profile.

## Current application commands (before M0)

These commands match the current source; they are not a claim that runtime validation has already passed. The initial audit found no backend packages in the available system Python. Use a controlled environment, not an arbitrary `python` executable.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn backend.main:app --reload
```

In another terminal:

```text
cd frontend
npm ci
npm run dev
```

On Windows use `npm.cmd` if PowerShell blocks `npm.ps1`; do not weaken execution policy merely to run npm. First pretrained inference may download weights; this belongs to explicit local validation, never ordinary automated tests. Until M0 improves ignore rules, inspect the working tree carefully and never stage local environments or dependencies.

## Planned setup and checks after M0

M0 must implement and verify these commands, or update this guide to the verified alternatives. Install uv through its supported installation process. CPU dependency sources and optional CUDA setup must be documented during M0.

```text
uv sync --locked --group dev
uv run --locked pre-commit install
uv run --locked uvicorn backend.main:app --reload
uv lock --check
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
uv run --locked pre-commit run --all-files
```

Target paths, coverage settings, and thresholds belong in pyproject.toml. Formatting fixes use `ruff check --fix .` and `ruff format .` through `uv run --locked`; inspect the resulting diff and avoid unrelated changes.

Planned frontend checks, from `frontend/`:

```text
npm ci
npm run lint
npm run format:check
npm run test:run
npm run build
```

Keep `.env` local and examples placeholder-only. Frontend build variables are public and must never contain provider credentials.

## Tests and regression policy

Use unit tests for algorithms/validation, contract tests for adapters, integration tests for API/CLI/storage, and end-to-end tests for meaningful user workflows. Use generated fixtures, tiny models, fake transports, and temporary directories.

External calls are disabled by default. Live tests require explicit selection, credentials, and approved spending; credential presence alone is not authorization. Routine tests require no GPU or pretrained download.

Regression expectations must follow the specification. Review intentional behavior changes before updating expected artifacts. Compare stable fields by IDs; exclude volatile timing explicitly. Justify numerical tolerances. Do not weaken tests to accommodate bugs.

## Dependencies and security checks

After M0, Python dependencies belong in pyproject.toml with uv.lock; any requirements export must be generated and labeled. Frontend dependencies remain in package.json/package-lock.json. Do not add a competing package manager.

Assess purpose, license, maintenance, transitive cost, and compatibility before adding dependencies. Keep provider SDKs and large model libraries optional with lazy imports and actionable missing-extra errors. Review updates and locks; do not blindly apply forced audit fixes.

M0 adds staged Gitleaks scanning and one CI secret scan. Local hooks and CI cover different entry points; avoid redundant scanners doing the same work. Use redacted output and narrow documented false-positive exceptions. Review dependency advisories using the chosen package tooling; do not add multiple overlapping audit services without benefit.

GitHub secret scanning, push protection, private vulnerability reporting, and rulesets depend on repository visibility/plan. Verify availability before recommending activation, and never change settings or incur fees without authorization. CI must work without paid security services. Do not expose secrets to untrusted PR code.

## Branches, commits, and PR preparation

Follow GitHub Flow and AGENTS.md. Example branches: `chore/m0-project-foundation`, `feat/m1-evaluation-core`, `fix/image-dimension-validation`. Example commits: `test: cover masked class changes`, `fix: validate decoded image dimensions`.

Before delivery:

1. Review the diff for unrelated files, secrets, generated content, and compatibility changes.
2. Run applicable checks; update docs and roadmap progress.
3. Commit logically, push the authorized feature branch, and verify the remote commit.
4. Provide a prefilled PR link with correct base/head/title/body. Leave opening, review, and merging to the user.

Describe the problem, resulting behavior, important decisions, actual validation, and limitations. Identify stacked dependencies and merge order. Pending CI is not passing CI. Implementation, validation, delivery, and merge are separate states.

## Extension checklist (interfaces arrive in M1–M5)

Do not invent a parallel framework before the documented interfaces exist.

| Extension | Required evidence |
| --- | --- |
| Model | Registered ID, capabilities, optional dependencies, request/response/error handling, contract tests, mock/live status |
| Dataset | Provenance/license/version, stable IDs/checksums, selection/splits, ground truth and answerability, safe loader and fixture |
| Perturbation | Coordinate/value domain, parameters/seeds, changed-pixel support, evidence assumptions, invariants |
| Metric | Definition/version, eligible population/denominator, failure/invalid handling, hand-calculated and pathological tests, offline recomputation |

## Documentation, bugs, and attribution

Version artifact and metric semantics independently from the package version. Document breaking changes and migrations without silently reinterpreting historical results. Significant decisions get ADRs; superseded decisions remain available.

Bug reports need reproduction steps, expected/actual behavior, versions, safe configuration, and redacted logs. Check attachments for private images, credentials, and sensitive provider outputs.

For vulnerabilities, use GitHub private reporting if enabled; otherwise request a private route from the maintainer. Do not invent a contact address or post exploitable details publicly. Exposed credentials need revocation; deleting a current file does not remove historical exposure.

Cite relevant models, datasets, methods, and frameworks. Citation does not replace license compliance. Adapted source needs exact provenance and retained notices. VLMEvalKit remains read-only.
