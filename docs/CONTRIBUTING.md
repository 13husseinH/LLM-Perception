# Contributing

Bug reports, fixes and documentation are welcome. Open an issue before starting a new model, dataset, perturbation or metric.

1. Fork the repository and branch from `main`.
2. Make one focused change, with tests.
3. Run the checks below.
4. Open a pull request that says what changed and why.

Never commit API keys, private images or raw model replies. Report vulnerabilities [privately](../SECURITY.md). Contributions are accepted under the [MIT license](../LICENSE). AI coding assistants must also follow [AGENTS.md](../AGENTS.md).

## Set up

You need Python 3.12, Node 22.12 or a later Node 22 release, and [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.13.10 or a later 0.13 release.

```text
uv sync --locked --group dev --extra classifiers --extra multimodal --extra anthropic
uv run --locked pre-commit install
cd frontend
npm ci
```

If Windows blocks a launcher, run its module instead, such as `uv run --locked python -m pre_commit`. If PowerShell blocks `npm`, use `npm.cmd`.

## Run the checks

The tests need no API keys, GPU or model weights. From the repository root:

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

## Guidelines

- Use [Conventional Commits](https://www.conventionalcommits.org/), such as `fix: validate image dimensions`.
- Use generated images and fake providers in tests. Never make live provider calls in the test suite.
- Don't weaken a test or regenerate its expected output to make it pass.
- Give new datasets, prompts, parsers and metrics a version. Don't change the meaning of an existing one.
- For a dataset, record its source, license, checksums, selection rules and labels.
- For a metric, define its denominator and how it treats failed and invalid replies.
- Check the license and maintenance of a new dependency. Keep provider SDKs optional.
- Record the origin and license of any adapted code, and keep its notices.

## Images

`uv run --locked python scripts/build_figures.py` rebuilds the banner and the test diagram. To retake the dashboard screenshot, set `UPDATE_SCREENSHOT=1` and run `npm run test:e2e -- screenshot` in `frontend/`.
