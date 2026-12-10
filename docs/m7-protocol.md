# M7 pre-registered protocol

**Pre-registered on 2026-12-06.** The text was frozen in commit `ceae587` at 18:00 UTC, and the first request was sent at 18:40 UTC. [M7 results](m7-results.md)

Since then, only the title, introduction, links and notes about approving the run have been edited. The inputs, settings, stop rules and analysis are unchanged. The frozen commit belongs to [pull request #23](https://github.com/13husseinH/XAI-Vision/pull/23), which was squash-merged after the run, so `main` received the [earlier text](https://github.com/13husseinH/XAI-Vision/blob/583e4ae/docs/m7-live-protocol.md) and the results together.

M7 sends the frozen M5 request plan to each model again, as a fresh run on free-tier accounts with paid usage disabled.

| Provider | Exact requested model | Thinking | Images | Image-free controls | Maximum attempts | Estimated paid cost | Maximum paid cost |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Gemini | `gemini-3.1-flash-lite` | minimal | 50 | 50 | 100 | USD 0 | USD 0 |
| Groq | `qwen/qwen3.8-27b` | none | 50 | 50 | 100 | USD 0 | USD 0 |

The total cap is 200 requests and USD 0, conditional on both approved accounts actually enforcing free-tier-only use at execution. M5 recorded 60,346 Gemini tokens and 47,825 Groq tokens on returned responses. Failed attempts had no reported usage. These historical totals provide scale, not a price quote or proof of current entitlement. Verify model availability and account billing settings before starting. Stop for review if either model or free-tier access is unavailable. Substitutions need a revised protocol.

## Inputs and execution

Use all 50 reviewed CC0 Cleveland Museum of Art vessel photographs from `cma-vessel-1.0`, manifest SHA-256 `4eacfc151110a37cba2e5c13aa9a93d54bfac68828402e4d4bc0bf257ec12d9b`. Each of the 10 development and 40 held-out artworks contributes one frozen 256 × 256 RGB PNG and one image-free control. Use the M5 deterministic request order, input hashes, labels and split assignments. Send only the following prompt and the image for the original condition. [Selection, item-level rights and transformations](museum-benchmark.md#provenance-and-review)

> In this image, is the vessel taller than it is wide? Include its visible lid and handles. Answer yes, no, or unknown. Answer unknown if the image does not provide enough information.

Use the locked compatible chat adapters, temperature 0, at most 128 completion tokens, 30-second request timeout, one in-flight request and at least six seconds between starts per provider. Honor longer provider cooldowns. Run one provider at a time. Use one **new** journal per provider for the whole M7 campaign and preserve the M5 journals. Use the supported primary-replicate setting (0). Record the candidate commit, installed version, UTC times, requested/returned IDs, input hashes, settings and attempt identifiers. Identical plan IDs can recur across campaigns. Join by campaign and provider as well as case ID.

## Stop and resume rules

- Allow exactly one attempt per planned condition per provider, including HTTP errors, rate limits, timeouts and uncertain completions. SDK retries and application retries are zero. Resume only unclaimed pending cases in the same journal.
- Supervise one admitted request at a time (`--max-new 1`) and inspect the committed outcome before admitting the next. Stop that provider on three consecutive rate limits, an authentication/permission/billing error, a model mismatch, or 90 elapsed minutes from its first start. Interrupt an outstanding wait at the deadline. A single rate limit consumes its case and retains its cooldown. Preserve unfinished observations as pending.
- Stop both runs on revoked consent, loss of free-tier assurance, any charge, or a manifest, request-count, privacy or journal-integrity discrepancy. Preserve the journals and report partial coverage. Continuing after a stop requires a decision. Never replace a failed case or top up a run to reach a target response count.

## Prespecified analysis

**Primary estimates** are held-out image accuracy and held-out image-free abstention recall by provider. Show correct / observed, observed / planned and correct / planned for each condition. Preserve bounded-token-1.0 and vessel-rates-1.0. Parser-invalid and truncated outputs are returned responses and score zero. On an image, abstention also scores zero. On an image-free control, abstention is success. Count rate limits, other failures and uncertain attempts separately from parser results. Report pending counts for early stops.

For finished compatible runs, report the paired Gemini-minus-Groq difference by split and condition, eligible / candidate pairs, and the existing source-artwork bootstrap (2,000 draws, seed 20261204, percentile 95% interval). Give unavailable estimates their reason. Report development results separately. Partial runs get descriptive coverage and outcomes. Comparisons with the saved M5 baseline are exploratory. Keep raw text, envelopes and journals private.
