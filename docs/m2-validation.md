# M2 validation

Implementation and local/live validation are complete. Final-head CI and merge are tracked by [PR #11](https://github.com/13husseinH/XAI-Vision/pull/11). The live runs include operational failures, preserved below rather than converted into answers or hidden by replacement.

## Offline evidence

The expanded full suite passed **79 Python tests with 95.93% combined application branch coverage**. This includes actual loopback HTTP serialization of OpenAI, Groq and Gemini profiles, payload image decoding, text-only requests, malformed output, refusal/truncation parsing, HTTP 400/401/403/429/500 handling, retry coordination, budgets, deterministic scene geometry, independent metric recomputation, interruption, checksum validation, HTML escaping and real HTTP timeouts.

Ruff lint/format, mypy (19 application source files), lock verification and the wheel build passed. The wheel smoke test exercises the installed CLI outside the checkout. Windows Application Control blocked the generated end-of-file hook launcher; the hook now uses the same installed Python module directly, matching the existing YAML-hook approach. No check or security policy was disabled.

The dependency advisory audit found no known vulnerabilities among 80 auditable installed packages. Existing CPU torch/torchvision distributions and the local project were skipped by the PyPI service; their absence from findings is not evidence of a new audit. Added dependency licenses were inspected from installed metadata: OpenAI/distro Apache-2.0, httpx/httpcore BSD-3-Clause, jiter MIT, sniffio MIT OR Apache-2.0, and tqdm MPL-2.0 AND MIT. They are ordinary dependencies, not copied source.

The first implementation commit `9469ada` passed all four [initial PR CI jobs](https://github.com/13husseinH/XAI-Vision/actions/runs/46221613839). The implementation/evidence head `26683a3` also passed [all four jobs](https://github.com/13husseinH/XAI-Vision/actions/runs/46223339218): Linux Python, Windows Python, frontend and redacted secret scanning. The final documentation checkpoint must pass latest-head CI before merge; [PR #11](https://github.com/13husseinH/XAI-Vision/pull/11) is authoritative for that live state.

The current `main` branch has no enforced GitHub protection rules; no settings were changed, and all four checks remain required by this workflow. A local pytest cache-directory permission warning did not affect test execution or coverage; CI validates fresh Linux/Windows environments.

The complete pixel-reading fixture run executed 120 primary and 15 fresh repeated observations. Its exact constructed answers and abstentions match all conditions. This demonstrates fixture arithmetic and pipeline behavior, not learned-model quality. An always-abstain fixture has zero answerable accuracy despite perfect abstention recall.

The unchanged frontend passes lint, formatting, seven component tests and production build. Coverage remains 100% statements/lines/functions and 96.42% branches. No new browser dashboard or browser E2E validation is claimed.

## Live pilot

Executed on 2026-11-29 UTC (November 28 locally), using the prespecified 12-scene subset and five conditions, plus 15 fresh repeats per provider. The user authorized free-tier Groq/Gemini use of synthetic images with no paid usage. Keys were resolved from the Windows user environment at execution, never copied into repository files or output.

| Primary metric | Gemini 3.1 Flash-Lite | Groq Qwen 3.8 27B |
| --- | --- | --- |
| Operational coverage | 60/60 | 52/60 |
| Answerable accuracy | 36/36 | 30/30 observed |
| Abstention recall | 12/24 | 22/22 observed |
| Unsupported-answer rate | 12/24 | 0/22 observed |
| Original/irrelevant consistency | 12/12 valid pairs | 9/9 valid pairs |
| Pair coverage | 12/12 | 9/12 |
| Invalid / refused / truncated outputs | 0 / 0 / 0 | 0 / 0 / 0 |
| Operational failures | None in primary population | Eight rate-limit failures |

Gemini correctly answered all original, irrelevant-masked and counterfactual cases, and abstained on all 12 relevant-removal cases. It nevertheless gave substantive answers on **all 12 image-free cases**. The payload was verified: no image, sample ID or ground truth was supplied. Accurate answers when evidence exists do not establish appropriate behavior when it is absent. The pixel fixture abstains in both missing-evidence conditions; these are genuine discrepancies from fixture behavior.

![Actual Gemini inputs and responses, including an unsupported image-free answer](assets/m2/gemini/conditions.png)

Groq returned all 15 repeated responses (nine correct answerable responses and six abstentions). Gemini returned 14: eight correct answerable responses, three abstentions and three unsupported image-free answers; `scene-00-irrelevant-r1` timed out with uncertain completion. A **separate one-request follow-up**, with a 120-second timeout and no retry, returned `red`. The original run retains its timeout and 14/15 repeated coverage. Follow-up data is not pooled into any original metrics. All primary Gemini cases and repeated condition types were exercised live; the experiment does not claim every original request succeeded.

Both providers used temperature 0, a 128-token output cap and identical prompts, seed, selection and shuffled order. Groq used non-thinking mode and 20-second spacing; Gemini used minimal thinking and five-second spacing. Internal preprocessing and reasoning settings differ, and Groq has missing primary responses: **this table is not a controlled model ranking**. OpenAI is HTTP-tested only.

## Quotas and provenance

Groq completed 75 attempts with 67 returned responses and eight quota failures. One additional diagnostic request confirmed a daily-token rejection: the account reported 199,121 used against a 200,000 limit and requested 2,130 more tokens. Successful responses from the run report only 71,872 input and 134 output tokens. Account quota debit cannot be reconstructed from those response counts alone; other account usage and reservation/accounting behavior are unknown. No paid fallback was used, and the long retry delay was not bypassed.

Gemini completed 75 attempts with 74 returned responses and one timeout; successful-response usage is 69,186 input and 74 output tokens. The follow-up is separately recorded. Both profiles used the authorized free-tier accounts with a zero paid budget. Actual billing is unavailable, not fabricated from usage counters.

Raw local runs remain in ignored `results/m2-groq`, `results/m2-gemini`, and `results/m2-gemini-followup`. The reviewed [Gemini projection](assets/m2/gemini/evidence.json), [separate follow-up](assets/m2/gemini/followup.json), and [Groq projection](assets/m2/groq/evidence.json) retain text, outcomes, usage, attempts, annotations and source hashes. Raw API envelopes and provider response IDs are omitted. The export recomputes metrics and verifies equality with local results. Raw observations were not rewritten.

The Gemini run records the exact source fingerprint of the delivered application modules. Both pilots retain their actual base commit and dirty working-tree state because implementation was underway. Groq ran before later error/report hardening and the Gemini profile; its fingerprint is not retroactively relabeled. The default generator has 24 records but 23 unique original images, with one same-split duplicate and none across splits. Other seeds producing cross-split duplicates are rejected.

## Limitations

Synthetic geometric tasks and held-out layouts test a narrow protocol. They are not natural-image benchmarks, a calibrated reliability estimate, causal evidence or a window into internal reasoning. The repeated subset is small; no population confidence intervals are claimed. Rate limits, free-tier availability and provider internals can change. Actual provider billing is not exposed by response token counts; unknown cost must remain unknown.

M2's behavior, failure distinctions, complete primary real-model pilot, fresh repeated requests, artifacts, HTTP tests and report requirements are satisfied. Operational failures are measured outcomes with explicit follow-up evidence, not concealed implementation failures. Richer controls and broader validation remain M3/M4; M3 has not begun.
