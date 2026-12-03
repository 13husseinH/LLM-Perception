# M3 validation and delivery

Implementation and offline validation are complete. **Required live validation is blocked; M3 must remain unmerged.** The M2 pilots do not substitute for the new controlled protocol.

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
| Two real configurations on compatible protocol | **Blocked** on credentials and current no-cost confirmation; frozen Groq/Gemini configurations prepared |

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

## Exact live blocker and completion steps

The user confirmed Groq and Gemini no-cost tiers and authorized synthetic-only M3 validation at a $0 budget via `uv run --env-file .env`. However, the supplied `C:\Users\hhg51\Downloads\XAI-Vision\.env` remained absent on recheck; no relevant credentials were available in the process or Windows user environment. The remaining blocker is credential availability, not spending approval. No M3 live requests, paid calls or credential values were produced during this implementation.

To finish, provide credentials through an environment available to the CLI or a local ignored dotenv file, using the already confirmed no-cost Groq/Gemini projects, with enough quota for **150 attempts per provider (135 image requests, 15 text-only requests)**. Give the agent only the variable names/file path and billing confirmation, never secret values in chat. If those models are unavailable, a replacement configuration requires capability review and a recorded protocol deviation; do not silently relabel it. Paid use needs a separately approved budget and conservative per-attempt cost bound.

Then create ignored local copies of `examples/m3-groq.json` and `examples/m3-gemini.json`, setting only `allow_external` and `free_tier_confirmed` true after confirmation, keeping `max_spend_usd` zero. Execute the frozen pilot with new output directories:

```text
uv run --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m3-groq-approved.json --dry-run
uv run --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m3-groq-approved.json
uv run --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m3-gemini-approved.json
uv run --locked python -m xai_vision.cli multimodal-report --run results/m3-groq
uv run --locked python -m xai_vision.cli multimodal-report --run results/m3-gemini
```

Retain observations, failures, effective model IDs/settings, hashes and repetitions separately. Compare protocol/seed/selection/input hashes before reporting coverage and per-condition/area outcomes; record thinking and pacing deviations. Do not erase quota/timeouts or pool follow-ups into original results. Update this record and the support matrix with actual evidence, rerun affected checks, push, verify all latest-head CI/review requirements, then merge and fast-forward local main. Until then, the PR stays open and main remains unchanged.

## Limits

The benchmark is synthetic, with fixed upper-panel questions and lower-panel controls. Equal area/shape does not remove position/content confounding. The full source set retains M2's 23 unique images among 24 records and no cross-split duplicates at the default seed. Blur/noise/segmentation answerability is intentionally unknown. No GPU/local-server, Anthropic live, uncertainty interval, real-data benchmark, resume, or dashboard validation is claimed. Those distinctions are preserved in the support matrix; M4 has not begun.

## PR delivery

[PR #14](https://github.com/13husseinH/XAI-Vision/pull/14) is open from `feat/m3-controlled-perturbations`, based on `030ea0e`. Implementation commit `156fca9` was pushed and its remote hash verified. Latest-head CI is tracked on the PR; merge remains blocked by required live validation. GitHub reported main unprotected; no repository settings were changed. An initial push was rejected by email privacy protection; the unpushed commit was amended using the same account's established noreply address from earlier repository commits, without changing identity configuration or disabling protection.
