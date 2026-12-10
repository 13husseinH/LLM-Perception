# Contributing to XAI-Vision

Bug reports, documentation fixes and code are welcome. For a larger change, such as a new model, dataset, perturbation or metric, open an issue first so we can agree on scope.

1. Fork the repository and create a branch from `main`.
2. [Set up the development environment](#set-up).
3. Make one focused change, with tests and documentation where they apply.
4. [Run the checks](#run-the-checks). They need no API keys, GPU or model downloads.
5. Open a pull request that says what changed, why, and which checks you ran.

Contributions are accepted under the project's [MIT license](LICENSE). Never commit API keys, private images or raw model responses. Report vulnerabilities privately, as described in [SECURITY.md](SECURITY.md#reporting-a-vulnerability).

The [architecture](docs/architecture.md) and [methodology](docs/methodology.md) pages give the background. [AGENTS.md](AGENTS.md) has additional rules for AI coding assistants.

## Set up

Use CPython 3.12, Node 22 (22.12 or later) and [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.13.10 or a later 0.13 release. CI runs on Windows and Linux x86-64. The lockfile uses CPU builds of PyTorch. Other platforms, Python versions and GPUs are untested.

From the repository root:

```text
uv sync --locked --group dev --extra classifiers --extra multimodal --extra anthropic
uv run --locked pre-commit install
```

The first hook run needs network access, because pre-commit builds the pinned Gitleaks scanner.

From `frontend/`:

```text
npm ci
```

**On Windows:**
- If PowerShell blocks `npm.ps1`, use `npm.cmd`.
- If Application Control blocks a generated launcher, run the module instead: `uv run --locked python -m xai_vision.cli` or `uv run --locked python -m pre_commit`.

## Run the app

Start the backend from the repository root, with one worker:

```text
uv run --locked --extra classifiers uvicorn backend.main:app --host 127.0.0.1 --port 8000 --limit-concurrency 8
```

Start the frontend from `frontend/` in a second terminal, then open <http://localhost:5173>:

```text
npm run dev
```

The first classifier request downloads official PyTorch weights. To change the API address, copy `frontend/.env.example` to `frontend/.env.local`. `VITE_` variables are visible in the browser, so never put secrets in them. For provider keys, see [external providers](docs/multimodal-experiments.md#external-providers).

## Run the checks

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

From `frontend/`:

```text
npm run lint
npm run format:check
npm run test:run
npm run build
npx --no-install playwright install chromium --only-shell
npm run test:e2e
```

On Linux, add `--with-deps` to the Playwright install if browser libraries are missing. Coverage floors are 85% for Python. For the frontend they are 85% for lines, statements and functions, and 80% for branches.

To test the app with the real pretrained classifiers, which may download weights:

```text
uv run --locked --extra classifiers python scripts/smoke_runtime.py --allow-downloads
```

## Rebuild the README images

The banner and test-design figure are generated from the repository root:

```text
uv run --locked python scripts/build_figures.py
```

The dashboard screenshot is captured by a Playwright test in `frontend/e2e/screenshot.spec.js`, which is skipped unless `UPDATE_SCREENSHOT=1` is set. With that variable set, run `npm run test:e2e -- screenshot` from `frontend/`.

## Testing policy

- Use generated images, tiny models, fake transports and temporary directories. Tests can use loopback sockets, but not external connections or pretrained downloads.
- Live provider calls are never part of the routine suite. They need explicit selection, credentials, and approved spending or confirmed free-tier use.
- Expected results follow the specification. Don't weaken a test or regenerate its expected output to make it pass. Justify numerical tolerances.

## Adding to the project

Extend the existing interfaces rather than adding a parallel framework.

| Extension | What to include |
| --- | --- |
| Model | Registered ID, capabilities, optional dependencies, request, response and error handling, contract tests, and whether it was tested live |
| Dataset | Source, license and version, stable IDs and checksums, selection rules and splits, ground truth and answerability, a validating loader and a fixture |
| Perturbation | Coordinates and value range, parameters and seed, changed pixels, assumptions about the evidence, and invariants |
| Metric | Definition and version, eligible population and denominator, handling of failures and invalid replies, hand-calculated tests, and offline recomputation |

Artifact and metric versions are separate from the package version. Document breaking changes, and never silently reinterpret earlier results. Record significant design choices as [decision records](docs/decisions/README.md).

## Dependencies

Python dependencies live in `pyproject.toml` and `uv.lock`, and frontend dependencies in `package.json` and `package-lock.json`. Before adding one, check its purpose, license, maintenance and transitive cost. Keep provider SDKs and large model libraries optional.

Review updates with `uv run --locked pip-audit`, and with `npm audit` in `frontend/`. `pip-audit` skips the CPU builds of PyTorch, so audit the matching upstream versions separately with `pip-audit --requirement <file> --no-deps --disable-pip`. Update React and React DOM together. Keep GitHub Actions pinned to full commit SHAs.

If you adapt third-party source, record its exact origin and license and keep its notices. Cite the models, datasets and methods you use.

## Commits and bug reports

Use [Conventional Commits](https://www.conventionalcommits.org/), such as `fix: validate decoded image dimensions`. Pull requests are squash-merged once CI passes.

Bug reports need steps to reproduce, expected and actual behavior, versions and redacted logs. Check attachments for private images, credentials and provider output.
