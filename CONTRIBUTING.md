# Contributing to XAI-Vision

Bug reports, documentation fixes and code are welcome. For a larger change, such as a new model, dataset, perturbation or metric, open an issue first so we can agree on scope.

## Quick path

1. Fork the repository and create a branch from `main`.
2. Set up the [development environment](#supported-development-environment).
3. Make one focused change, with tests and documentation where they apply.
4. Run the [quality checks](#quality-checks-implemented). They need no API keys, GPU or model downloads.
5. Open a pull request that says what changed, why, and which checks you ran.

Contributions are accepted under the project's [MIT license](LICENSE). Never commit API keys, private images or raw model responses. Report vulnerabilities privately, as described in [SECURITY.md](SECURITY.md).

The rest of this guide is the detailed reference.

## Background

Read [AGENTS.md](AGENTS.md), [ROADMAP.md](ROADMAP.md), [architecture](docs/architecture.md), and [methodology](docs/methodology.md). These are living documents; keep behavior and documentation synchronized.

## Supported development environment

Use CPython 3.12, Node 22 (at least 22.12), and uv 0.13.10. Windows and Linux x86-64 are the initial targets. Exact local versions and validation are recorded in [M0 validation](docs/m0-validation.md); CI checks both operating systems. The committed uv lock uses official CPU PyTorch wheels on Windows/Linux. CUDA and other Python versions are not validated installation profiles yet.

Install uv using its [official installation instructions](https://docs.astral.sh/uv/getting-started/installation/), then from the repository root:

```text
uv sync --locked --group dev --extra classifiers --extra multimodal --extra anthropic
uv run --locked pre-commit install
```

Check `uv --version` before setup. If a standalone installation is outdated, use `uv self update 0.13.10`; for a package-manager installation, update through that manager. Check `Get-Command uv -All` on PowerShell or `command -v uv` on POSIX if a different executable shadows the intended version. Keep the project version requirement intact.

uv can obtain compatible CPython if absent. Activation is unnecessary: `uv run` selects the project environment. Initial hook setup needs network access and builds the pinned upstream Gitleaks Go hook; pre-commit manages its language environment. No commercial scanner service is required.

From `frontend/`:

```text
npm ci
```

On Windows, use `npm.cmd` when PowerShell blocks `npm.ps1`; no execution-policy weakening is necessary. Do not use a system Python or mix pip installs into the locked environment. `requirements.txt` has been removed in favor of pyproject.toml/uv.lock.

## Run locally

Backend (repository root):

```text
uv run --locked --extra classifiers uvicorn backend.main:app --host 127.0.0.1 --port 8000 --limit-concurrency 8
```

Frontend (separate terminal, `frontend/`):

```text
npm run dev
```

Open http://localhost:5173. Both classifiers run locally; first use downloads official weights. No uploaded image goes to an external model provider. See [SECURITY.md](SECURITY.md) for upload limits and local-only deployment assumptions. Keep one server worker; contention returns 503. Restart after code changes, or use `--reload` for development only.

Optional frontend configuration: copy `frontend/.env.example` to `.env.local` in that directory. `VITE_API_BASE_URL` is public browser configuration, never a place for secrets. Default CORS permits localhost/127.0.0.1 port 5173 only.

Provider credentials are optional. Groq prefers `XAI_GROQ_API_KEY` and Gemini prefers `XAI_GEMINI_API_KEY`. When the corresponding project variable is unset, the CLI uses `GROQ_API_KEY` or `GEMINI_API_KEY` respectively. See [credential setup and optional uv dotenv loading](docs/m2-experiments.md#external-providers). Never put provider secrets in frontend configuration.

## Quality checks (implemented)

From the repository root:

```text
uv lock --check
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked --extra classifiers --extra multimodal --extra anthropic python -m pytest
uv build
uv run --locked python scripts/audit_distributions.py
uv run --locked python scripts/check_wheel.py
uv run --locked pre-commit run --all-files
```

The distribution checks install the wheel and sdist into separate temporary environments with locked base dependencies. For a private candidate, verify the decompressed archives with Gitleaks and retain the two tested files and their hashes. [M7 verification commands](docs/m7-candidate.md)

Python tests include branch coverage for all backend and src/xai_vision files with an 85% floor. This is a regression floor, not a scientific-validity claim; M0 measured 100%; M1 results are in docs/m1-validation.md. No application files are hidden from coverage. Type checking covers every application module; only torchvision's unavailable typing metadata is explicitly accommodated.

From `frontend/`:

```text
npm run lint
npm run format:check
npm run test:run
npm run build
npx --no-install playwright install chromium --only-shell
npm run test:e2e
```

Component coverage includes the classifier and dashboard components and the dashboard API client. Thresholds are 85% for lines, statements and functions and 80% for branches. Vitest uses mock responses. Playwright starts the installed Python API on port 18173 and Vite on 14173, reads the committed M5 runs and creates offline fixture jobs under ignored `frontend/test-results/`. On Linux, use `playwright install --with-deps chromium --only-shell` via npx if system browser libraries are missing. [Dashboard walkthrough](docs/m6-dashboard.md)

Formatting fixes: `uv run --locked ruff check --fix .`, `uv run --locked ruff format .`, and frontend `npm run format`. Review the diff.

Dependency review: `uv run --locked pip-audit` and frontend `npm audit`. Advisory services require network; locks and tests remain the reproducibility source. Inspect skipped packages: CPU PyTorch wheel versions need a separate matching upstream-release audit, described in [M0 validation](docs/m0-validation.md).

## Opt-in real runtime check

After both installs, from the root:

```text
uv run --locked --extra classifiers python scripts/smoke_runtime.py --allow-downloads
```

This starts loopback Uvicorn/Vite on temporary ports, creates a synthetic image, tests invalid input and both official pretrained models, prints structural results, and shuts down its own processes. It may download weights. It is intentionally outside pytest/CI. Standard tests prohibit external sockets/weight downloads while allowing Windows asyncio's internal loopback socketpair.

## Available versus future functionality

The shared classifier engine, installed CLI, seeded pixel interventions, signed region metrics and versioned artifacts are implemented. See [M1 experiments](docs/m1-experiments.md). M2 adds a synthetic multimodal strategy with typed responses/failures, optional provider profiles, request policies, metric recomputation and static reports; see [M2 experiments](docs/m2-experiments.md). M3 adds controlled interventions and optional native Anthropic support; see [M3 experiments](docs/m3-experiments.md) and the [support matrix](docs/model-support.md). M5 adds a resumable SQLite runner, offline export and compatible-run comparison. See the [museum benchmark guide](docs/m5-benchmark.md).

On Windows with Application Control, generated console launchers may be blocked; the equivalent `uv run --locked python -m xai_vision.cli ...` entry point is supported. No security-policy changes are needed.

## Tests and regression policy

Use unit tests for algorithms/validation, contract tests for adapters, integration tests for API/CLI/storage, and end-to-end tests for meaningful user workflows. Use generated fixtures, tiny models, fake transports, and temporary directories.

External calls are disabled by default. Live tests require explicit selection, credentials, and approved spending or confirmed free-tier use; credential presence alone is not authorization. Routine tests require no GPU or pretrained download. Tests allow literal loopback sockets for the M2 HTTP fixture and Windows socketpair; external socket connections and pretrained downloads stay forbidden. Include the `multimodal` extra when running the complete adapter suite, as CI does.

Regression expectations must follow the specification. Review intentional behavior changes before updating expected artifacts. Compare stable fields by IDs; exclude volatile timing explicitly. Justify numerical tolerances. Do not weaken tests to accommodate bugs.

## Dependencies and security checks

Python dependencies belong in pyproject.toml with uv.lock; any requirements export must be generated and labeled. Frontend dependencies remain in package.json/package-lock.json. Do not add a competing package manager.

Assess purpose, license, maintenance, transitive cost, and compatibility before adding dependencies. Keep provider SDKs and large model libraries optional with lazy imports and actionable missing-extra errors. Review updates and locks; do not blindly apply forced audit fixes.

Dependabot checks weekly. Related version updates are grouped: React/React DOM, Vitest/its plugins, torch/torchvision, and GitHub Actions. React security updates have a separate matching group. Groups reduce PR noise; they do not prove compatibility or authorize automatic merges. React and React DOM use matching exact versions; validate them together with `npm ci --strict-peer-deps`, `npm ls react react-dom`, frontend checks/build and `npm audit`. Review release notes, removed APIs, runner requirements and transitive changes before merging any major update. Keep full verified Action SHA pins, read-only workflow permissions and explicit cache settings. See [the post-M1 maintenance review](docs/dependency-maintenance.md).

M0 provides staged Gitleaks scanning and one CI secret scan. Local hooks and CI cover different entry points; avoid redundant scanners doing the same work. Use redacted output and narrow documented false-positive exceptions. Review dependency advisories using the chosen package tooling; do not add multiple overlapping audit services without benefit.

GitHub secret scanning, push protection, private vulnerability reporting, and rulesets depend on repository visibility/plan. Verify availability before recommending activation, and never change settings or incur fees without authorization. CI must work without paid security services. Do not expose secrets to untrusted PR code.

## Branches, commits, and PR preparation

Follow GitHub Flow and AGENTS.md. Example branches: `chore/m0-project-foundation`, `feat/m1-evaluation-core`, `fix/image-dimension-validation`. Example commits: `test: cover masked class changes`, `fix: validate decoded image dimensions`.

Before delivery:

1. Review the diff for unrelated files, secrets, generated content, and compatibility changes.
2. Run applicable checks; update docs and roadmap progress.
3. Commit logically, push the authorized feature branch, and verify the remote commit.
4. Follow the current user prompt for GitHub operations. Without PR-creation authorization, provide a prefilled link. When authorized, open or resume the actual PR. When merge is authorized, verify required checks on the latest head and required reviews, merge through GitHub respecting protection, verify the merge, and fast-forward local `main`. Do not bypass requirements or treat one authorization as permission for future merges.

Use the existing Git identity and authenticated GitHub account. Do not add AI co-authors, assignees, or reviewers. Repository guidance is a workflow default, not a permanent veto of explicit user authorization.

Describe the problem, resulting behavior, important decisions, actual validation, and limitations. Identify stacked dependencies and merge order. Pending CI is not passing CI. Implementation, validation, delivery, and merge are separate states.

## Extension checklist

Extend the existing interfaces instead of adding a parallel framework.

| Extension | Required evidence |
| --- | --- |
| Model | Registered ID, capabilities, optional dependencies, request/response/error handling, contract tests, mock/live status |
| Dataset | Provenance/license/version, stable IDs/checksums, selection/splits, ground truth and answerability, safe loader and fixture |
| Perturbation | Coordinate/value domain, parameters/seeds, changed-pixel support, evidence assumptions, invariants |
| Metric | Definition/version, eligible population/denominator, failure/invalid handling, hand-calculated and pathological tests, offline recomputation |

## Documentation, bugs, and attribution

Version artifact and metric semantics independently from the package version. Document breaking changes and migrations without silently reinterpreting historical results. Significant decisions get ADRs; superseded decisions remain available.

Bug reports need reproduction steps, expected/actual behavior, versions, safe configuration, and redacted logs. Check attachments for private images, credentials, and sensitive provider outputs.

For vulnerabilities, follow [SECURITY.md](SECURITY.md#reporting-a-vulnerability). Do not post exploitable details publicly.

Cite relevant models, datasets, methods, and frameworks. Citation does not replace license compliance. Adapted source needs exact provenance and retained notices. VLMEvalKit remains read-only.
