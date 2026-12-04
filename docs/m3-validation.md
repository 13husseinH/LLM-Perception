# M3 validation and delivery

Implementation and offline validation are complete. The live comparison below uses the M3 protocol on the merged implementation.

## Acceptance evidence

| Requirement | Evidence / state |
| --- | --- |
| Region/segmentation masks, blur and pixel noise | Implemented in `perturbations.py`; tiny/odd images, binary annotations, seeded reproducibility, clipping, support and immutability tested |
| Matched controls | Equal-shape translations, exact area, no forbidden overlap; impossible controls explicitly rejected; both generated area levels checked |
| Evidence and answerability | Intended/changed/evidence masks and hashes, parameters, seeds and pair identities persisted; removed/retained/altered/uncertain states; null answerability excluded transparently |
| Area strata and counterfactuals | Fixed bins with denominators and uncertain counts; controlled changes have different known answers and no changes outside evidence |
| Anthropic | Official optional SDK, native Messages payloads, image/text-only HTTP serialization, failure/timeout/retry contracts, refusal/truncation/malformed handling and CLI credential validation |
| Google support | Existing M2 compatible profile reused; no duplicate native integration |
| Optional local VLM and support matrix | [Documented integration boundary and tested client profiles](m3-experiments.md#optional-separately-served-local-vlm); [configuration matrix](model-support.md) distinguishes fixture/HTTP/live evidence |
| Two real configurations on compatible protocol | Groq and Gemini accepted live requests on the frozen protocol. Full results are pending. |

## Local verification

- Full offline suite: **166 tests passed**, **95.96% combined branch-inclusive coverage**. No external sockets or pretrained downloads in tests. Anthropic shares actual loopback error/retry/timeout cases with the compatible adapter. An initial retry fixture incorrectly returned an OpenAI envelope to Anthropic; the fixture now supplies the native envelope and the full suite passes.
- Ruff lint/format, mypy across 21 application files, and locked dependency checks passed.
- Wheel/sdist build passed. Installed-wheel execution outside the checkout passed classifier, M2 and M3 CLI workflows.
- Repository pre-commit hooks, including redacted Gitleaks, passed. No secret/cache/weights/results files are tracked.
- Frontend lint, formatting, seven component tests and production build passed. Coverage: 100% statements/lines/functions, 96.42% branches. No frontend workflow expansion or browser E2E claim.
- Python advisory audit reported no known vulnerabilities among auditable packages; CPU torch/torchvision and the local project were skipped by the PyPI service, so this is not an audit claim for those distributions.
- Added optional SDK dependencies: Anthropic 0.125.0 and docstring-parser 0.18.0, both MIT according to installed metadata. No copied upstream source.
- A frontend audit found [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m) in ESLint's transitive cross-spawn 7.0.6. Reviewed the Windows escaping fixes and subsequent batch-path fix; updated only that locked dependency to 7.1.2 within ESLint's existing range. Repeated frontend checks pass; npm audit reports zero vulnerabilities. No forced dependency update or disabled check.

The actual CLI mock pilot is retained locally in ignored `results/m3-mock-final`. It completed 120 primary and 30 fresh repeated observations, and offline recomputation succeeded. Primary known-answerable accuracy is 48/48; known-unanswerable abstention is 36/36; all 120 requests returned outcomes. The 36 uncertain-answerability observations remain in coverage: the simple pixel reader produces 12 invalid answers among those cases, preserved as invalid rather than reclassified. Repeats have 12/12 correct known-answerable and 9/9 abstained known-unanswerable cases, with nine uncertain cases and three invalid outputs. These are fixture results, not learned-model performance.

## Live comparison on 2026-12-04

Both pilots used the clean merge commit `614e718f96dbcae28c5a20743fb35c0862bcb7f3`, Python 3.12.16, OpenAI SDK 2.54.0 and seed 20261128. The account owner confirmed no-cost use for both projects. Each approved local configuration differs from its committed example only in the two consent flags. The paid budget was $0. Provider billing is unavailable in the run artifacts.

The dataset manifests match byte for byte across providers (SHA-256 `86659ca44dfe509f15fd05c55131f78283bad17294250828b3ddad4c430a130f`). They identify the prompts, expected answers, images and masks by condition. The shuffled plans also match (SHA-256 `94c36aa4cef73add688c39ca10af17b3d2af53034f1eef0e54fc47f7f02226a2`). Each plan covers 12 synthetic scenes across ten conditions, with 120 primary observations and 30 fresh repetitions on scenes 00, 08 and 16. Of the 150 planned requests, 135 contain a synthetic 256 by 256 RGB PNG and 15 are text-only controls.

Both configurations use temperature 0, a 128-token output cap, one attempt per observation, a 120-second timeout and a two-hour deadline. Groq requests `qwen/qwen3.8-27b` with thinking disabled and 20-second spacing. Gemini requests `gemini-3.1-flash-lite` with minimal thinking and five-second spacing. Each provider processes one request at a time.

The runs use the ignored configurations and output directories from the [experiment guide](m3-experiments.md). After setting the consent flags on copies of the examples, use new output directories for each run.

```text
uv run --env-file .env --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m3-groq-approved.json
uv run --env-file .env --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m3-gemini-approved.json
uv run --locked python -m xai_vision.cli multimodal-report --run results/m3-groq
uv run --locked python -m xai_vision.cli multimodal-report --run results/m3-gemini
```

Both providers have returned live observations. Results will be reported after offline recomputation.

## Limits

The benchmark is synthetic, with fixed upper-panel questions and lower-panel controls. Equal area/shape does not remove position/content confounding. The full source set retains M2's 23 unique images among 24 records and no cross-split duplicates at the default seed. Blur/noise/segmentation answerability is intentionally unknown. No GPU/local-server, Anthropic live, uncertainty interval, real-data benchmark, resume, or dashboard validation is claimed. Those distinctions are preserved in the support matrix; M4 has not begun.

## PR delivery

[PR #14](https://github.com/13husseinH/XAI-Vision/pull/14) merged into main at `614e718`. Its Windows and Linux Python jobs, frontend job and secret scan [passed](https://github.com/13husseinH/XAI-Vision/actions/runs/47010534057). The validation evidence follows on `docs/m3-live-validation`, based directly on that merge.
