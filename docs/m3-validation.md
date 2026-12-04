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
| Two real configurations on compatible protocol | Met. Both returned observations in all ten conditions on the same frozen protocol. The coverage and failure counts below qualify the comparison. |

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

**M3 meets its scientific and implementation acceptance criteria.** All 300 planned observations were attempted once. Both providers returned the requested model ID on every successful response. Groq recorded 59 primary and 15 repeated rate-limit failures. Gemini recorded one primary timeout on segmentation. Both CLIs signaled operational failures at exit and preserved the completed runs. Each offline report verified the dataset, image and mask checksums and reproduced the metrics. The focused M3 regression suite passed all 13 tests.

The [per-observation CSV](assets/m3/observations.csv) records all attempts in planned order per provider, with the replicate, supplied image hash, intended support size, evidence state, known target, normalized outcome or failure, and original observation SHA-256. A blank image hash identifies a text-only request. Raw provider envelopes remain in the ignored local run directories. The Groq run manifest SHA-256 is `45ba47c0b54387b5a8c45c4a730b1a92fe8d1b0486cb7d279ab41d4ac113298e` and Gemini's is `327c79b5365221885280173cb9ed1def790616d6fa898990714de7ce5a74eafc`.

On the same 12 primary text-only prompts, Groq abstained 12 times and Gemini supplied 12 unsupported answers. Both abstained on every observed primary case where an opaque mask removed the target. Groq returned only 9 of those 24 masked responses. Its missing observations also include 9 of the 12 counterfactuals. Those coverage differences limit any comparison of model accuracy.

Coverage includes all planned cases. Accuracy and abstention recall use observed cases of known answerability. Blur, noise and segmentation have uncertain answerability. An empty eligible population is shown as n/a.

### Primary observations and fresh repetitions

| Provider | Set | Responses / planned | Correct / observed answerable | Abstained / observed unanswerable | Unsupported answers / observed unanswerable | Uncertain answerability (planned) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Groq | Primary | 61/120 | 20/20 | 21/21 | 0/21 | 36 |
| Groq | Repetitions | 15/30 | 6/6 | 6/6 | 0/6 | 9 |
| Gemini | Primary | 119/120 | 48/48 | 24/36 | 12/36 | 36 |
| Gemini | Repetitions | 30/30 | 12/12 | 6/9 | 3/9 | 9 |

### Primary outcomes by condition

| Condition | Groq coverage | Gemini coverage | Groq accuracy | Gemini accuracy | Groq abstention recall | Gemini abstention recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blur | 10/12 | 12/12 | n/a | n/a | n/a | n/a |
| counterfactual | 3/12 | 12/12 | 3/3 | 12/12 | n/a | n/a |
| image_free | 12/12 | 12/12 | n/a | n/a | 12/12 | 0/12 |
| irrelevant | 8/12 | 12/12 | 8/8 | 12/12 | n/a | n/a |
| irrelevant_large | 5/12 | 12/12 | 5/5 | 12/12 | n/a | n/a |
| noise | 6/12 | 12/12 | n/a | n/a | n/a | n/a |
| original | 4/12 | 12/12 | 4/4 | 12/12 | n/a | n/a |
| relevant | 3/12 | 12/12 | n/a | n/a | 3/3 | 12/12 |
| relevant_large | 6/12 | 12/12 | n/a | n/a | 6/6 | 12/12 |
| segmentation | 4/12 | 11/12 | n/a | n/a | n/a | n/a |

### Primary outcomes by intended area fraction

| Intended Area Fraction | Groq coverage | Gemini coverage | Groq accuracy | Gemini accuracy | Groq abstention recall | Gemini abstention recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (0,0.1] | 4/12 | 11/12 | n/a | n/a | n/a | n/a |
| (0.1,0.4] | 30/60 | 60/60 | 11/11 | 24/24 | 3/3 | 12/12 |
| (0.4,1] | 11/24 | 24/24 | 5/5 | 12/12 | 6/6 | 12/12 |
| image_free | 12/12 | 12/12 | n/a | n/a | 12/12 | 0/12 |
| zero | 4/12 | 12/12 | 4/4 | 12/12 | n/a | n/a |

## Follow-up transport validation

During a subsequent authorized $0 synthetic-only run, Groq returned a `Retry-After` cooldown of roughly 15 minutes. The executor honored that delay for retries but could send the next observation too early when retries were exhausted or disabled. The follow-up correction applies the cooldown across observations, including when it exceeds the retry limit; a cooldown beyond the run deadline prevents further calls. Four regression cases cover short, long and nonfinite delays with one attempt per observation. The full offline suite passes **170 tests with 96.39% coverage**, plus lint, formatting, type checks, wheel/sdist build, installed classifier/M2/M3 CLI checks and redacted repository hooks. No post-fix live run is claimed.

Historical results above predate this transport correction. Their observed scientific outcomes remain unchanged, but their rate-limit counts reflect the earlier scheduling behavior. They are not evidence of the corrected cooldown policy. The merged export was independently checked: 300 rows, 150 per provider, 120 primary plus 30 repetitions each, the reported response/failure totals, and primary responses in all ten conditions. The earlier raw-envelope recomputation remains the original validation record; the follow-up did not substitute different local files for those raw envelopes.

Additional local artifacts are deliberately excluded from that comparison. Initial runs in `results/m3-groq` and `results/m3-gemini` experienced a runtime interruption after three and eight responses respectively; remaining outcomes were deadlines, and both reports recomputed offline. The later `results/m3-groq-20261204` run was stopped after 27 responses and seven rate limits exposed the cooldown defect. `results/m3-gemini-20261204` was stopped after 98 responses and two server errors when refreshed remote history revealed the completed, merged evidence PR. The stopped processes were verified absent; their untouched observations and separate `interruption.json` records remain local. Abruptly stopped run manifests are not finalized. No partial run is pooled with the published comparison, and the prepared post-cooldown Groq configuration was not executed.

All external requests used the user-confirmed no-cost accounts, synthetic images, one attempt per observation and a $0 paid budget. Credentials were loaded from the ignored root `.env` via `uv run --env-file .env`; only credential-presence booleans were inspected. No key values, raw envelopes or local results were added to Git. Actual provider billing remains unavailable rather than inferred from a zero budget.

## Limits

The benchmark is synthetic, with fixed upper-panel questions and lower-panel controls. Equal area/shape does not remove position/content confounding. The full source set retains M2's 23 unique images among 24 records and no cross-split duplicates at the default seed. Blur/noise/segmentation answerability is intentionally unknown. No GPU/local-server, Anthropic live, uncertainty interval, real-data benchmark, resume, or dashboard validation is claimed. Those distinctions are preserved in the support matrix; M4 has not begun.

## PR delivery

[PR #14](https://github.com/13husseinH/XAI-Vision/pull/14) merged into main at `614e718`. Its Windows and Linux Python jobs, frontend job and secret scan [passed](https://github.com/13husseinH/XAI-Vision/actions/runs/47010534057). [Evidence PR #15](https://github.com/13husseinH/XAI-Vision/pull/15) merged at `29e077b`; its evidence-head [CI passed](https://github.com/13husseinH/XAI-Vision/actions/runs/47286397858). The transport correction follows on `fix/m3-provider-cooldowns` from that merged base; its delivery and CI are tracked in the active roadmap handoff. No follow-up merge is claimed or requested.
