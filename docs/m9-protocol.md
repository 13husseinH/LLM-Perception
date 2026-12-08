# M9 pre-registered protocol

**Status:** approved and frozen. The owner approved this protocol as written at `a307107`, the head of [#30](https://github.com/13husseinH/XAI-Vision/pull/30), which was squash-merged as `f378762`. The rules below are unchanged since that commit. A live run needs its own authorization.

M9 repeats the M8 measurement with a prompt designed around the M7 and M8 failures. In M8, none of Groq's image replies began with yes, no or unknown, and Groq answered "no" to every image-free control instead of abstaining ([M8 results](m8-live-results.md)). M9 asks the model to put its answer first, and tells it explicitly to answer unknown when no image is provided. The parser, models, token limit, timeout, budget, retries and stop rules stay as in M8, with two changes argued for [below](#changes-from-m8-and-why): wider request spacing and a pre-registered resume rule.

## How these rules were chosen

The prompt and the settings come from the aggregate results published in [docs/m7-live-results.md](m7-live-results.md), [docs/m8-live-results.md](m8-live-results.md) and [docs/assets/m8/analysis.json](assets/m8/analysis.json): counts of parser outcomes, finish reasons, rate limits and reported token totals. No M7 or M8 response text, envelope or response export was opened, rescored or used to write the prompt, and the prompt has not been tried on any model. The [synthetic fixtures](#synthetic-fixtures) below are the only replies the prompt and parser were checked against.

Disclosure: the author of this draft also prepared the M7 and M8 results.

## Inputs, models and settings

| Provider | Exact requested model | Thinking | Images | Image-free controls | Maximum attempts | Paid budget |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Gemini | `gemini-3.1-flash-lite` | minimal | 50 | 50 | 100 | USD 0 |
| Groq | `qwen/qwen3.8-27b` | none | 50 | 50 | 100 | USD 0 |

- **Inputs:** unchanged from M8. All 50 artworks of `cma-vessel-1.0` (manifest SHA-256 `4eacfc151110a37cba2e5c13aa9a93d54bfac68828402e4d4bc0bf257ec12d9b`), 10 development and 40 held out. Each contributes one image request and one image-free control, in the M5 request order, with the same input hashes, labels and splits.
- **Prompt:** prompt version `answer-first-1.0`, selected with `--prompt-version answer-first-1.0`. It keeps the manifest question and replaces only the answer instructions:

<!-- prompt:start -->
> In this image, is the vessel taller than it is wide? Include its visible lid and handles. Begin your reply with one word: yes, no, or unknown. Put any explanation after that word. If no image is provided, answer unknown. Also answer unknown if the image does not provide enough information.
<!-- prompt:end -->

  The same prompt is sent with and without an image. `tests/test_m9_prompt.py` checks that this quotation matches the code exactly.
- **Generation:** temperature 0 and at most 512 completion tokens for both providers, as in M8.
- **Execution:**
  - 60-second request timeout and one request in flight, as in M8.
  - **At least 15 seconds between request starts** (M8: 6 seconds). Honor longer provider cooldowns.
  - One provider at a time, Gemini first, with one new private journal per provider under `results/m9-v1/`.
  - Replicate 0 only.
  - Record the same run identity as M8: commit, installed version, UTC times, requested and returned model IDs, input hashes, settings, prompt version and attempt IDs.

### Why this prompt

- **Same question.** The question sentence and the lid-and-handles clause are unchanged, so the visual task and its labels are the same as in M5 to M8. Only the answer instructions change.
- **Answer first.** The primary parser reads only the start of a reply. "Begin your reply with one word" states that requirement directly. The M8 instruction, "Answer yes, no, or unknown", allowed an explanation to come first.
- **Explanations allowed after.** Forbidding all explanation would ask the models to change two things at once. Allowing it after the answer word means a model inclined to explain can still comply, and the parser still credits the leading word.
- **Explicit missing-image rule.** The M8 prompt said to answer unknown only "if the image does not provide enough information". A model may not apply that to a request that carries no image at all. "If no image is provided, answer unknown" names that case. The M8 sentence stays, so an unclear image is still covered.
- **One prompt for both conditions.** The image-free control is the same request without the image, so the only difference between conditions is the image.

## Changes from M8 and why

Everything not listed here is unchanged from the approved [M8 protocol](m8-protocol.md), frozen at `b1005a0`.

1. **Prompt:** `answer-first-1.0`, as above. This is the intervention M9 tests.
2. **Request spacing: at least 15 seconds between starts, for both providers.**
   - In M8, Groq lost 19 of 100 cases to rate limits, all on image requests. With no retries, each one is a lost observation. Its held-out image cell had 24 observed responses, only 4 above the reporting floor.
   - **Estimate.** Groq reported 48,841 tokens over 81 responses. The 50 controls used 2 completion tokens each, so the 31 image responses averaged at most about 1,570 tokens each, input included.
   - The only published Groq limit for this model is 8,000 tokens a minute, a Developer-plan base figure. The free-plan figure is unpublished.
   - **At 6 seconds,** up to 10 requests start in a minute. Five image requests already come to about 7,860 tokens, and a run of more images exceeds 8,000.
   - **At 15 seconds,** at most 4 requests start in a minute. Four image requests come to about 6,290 tokens. If the limit counted the full 512-token allowance instead of the tokens used, four would still come to at most about 7,930: each reply counted as 512 tokens instead of the at least 101 that M8 image replies used.
   - The rate-limit pattern fits this estimate but doesn't prove the cause. The answer-first prompt may shorten replies, but explanations are allowed, so the estimate doesn't count on it.
   - Gemini gets the same spacing, so the paired comparison keeps identical settings.
   - **Cost:** a run takes at least 25 minutes instead of 10. The request count, budget and worst-case token total are unchanged, and the 150-minute deadline still covers the worst case, because a request that reaches the 60-second timeout already outlasts the spacing.
3. **One pre-registered resume after certain stops** ([below](#resume-after-a-stop)).
   - On 2026-12-08 the owner authorized one resume of M8 Gemini's 92 pending cases. It couldn't send a request. M8 said only that "continuing needs the owner's decision" and gave no terms. Under its rules as written, the 150-minute deadline had passed and the second operational-failure trigger still applied.
   - A provider outage can stop a run without saying anything about the model, as Gemini's did in M8. M9 fixes the terms of one resume in advance, instead of leaving them to a decision made after the results are known.

## Answer parsing, token limit and abstention

- **Primary parser:** `leading-answer-1.0`, unchanged. Its rules are those of [M8 section a](m8-protocol.md#a-answer-parsing), and its implementation is `src/xai_vision/answer_parsing.py`.
- **Strict secondary metric:** `bounded-token-1.0`, unchanged, reported for continuity. Under this prompt, a correct answer word followed by an explanation is strict-invalid. The strict metric therefore measures one-word compliance, which the prompt doesn't require.
- **Token limit and truncation:** 512 completion tokens, with truncated replies scored as in [M8 section b](m8-protocol.md#b-token-limit-and-truncation). An answer word committed before the cut stands and is flagged `truncated`.
- **Abstention:** as in [M8 section c](m8-protocol.md#c-abstention). A leading `unknown` and a missing-image statement both count, and there is no hand adjudication.

The parser is not changed for M9, so any difference from M8 comes from the prompt, the spacing and the day of the run, not from scoring.

### Synthetic fixtures

These replies were written for this protocol to illustrate compliant and non-compliant replies to the answer-first prompt. `tests/test_m9_prompt.py` parses this table and checks every row against `leading-answer-1.0`. `\n` marks a line break, and `length` means the reply hit the token limit.

<!-- m9-fixtures:start -->
| Reply | Finish | Status | Answer | Basis |
| --- | --- | --- | --- | --- |
| `Yes. The lid and handles make it taller than it is wide.` | stop | answer | yes | leading_answer |
| `Yes, it is taller than it is wide.` | stop | answer | yes | leading_answer |
| `No — the body is much wider than it is tall.` | stop | answer | no | leading_answer |
| `**No**\n\nThe vessel is wider than it is tall.` | stop | answer | no | leading_answer |
| `unknown` | stop | abstention | - | unknown |
| `Unknown. No image was provided, so I can't judge the vessel.` | stop | abstention | - | unknown |
| `Unknown — there is no image to examine.` | stop | abstention | - | unknown |
| `No image was attached, so the answer is unknown.` | stop | abstention | - | missing_image |
| `The vessel is taller than it is wide. Yes.` | stop | invalid | - | no_leading_choice |
| `Based on the image, the answer is yes.` | stop | invalid | - | no_leading_choice |
| `No, I don't see an image.` | stop | invalid | - | conflict |
| `Yes/no: yes` | stop | invalid | - | multiple_choices |
| `Yes. The vessel rises above its` | length | answer | yes | leading_answer |
| `The vessel's height, including the` | length | truncated | - | no_leading_choice |
<!-- m9-fixtures:end -->

## Analysis, sample size, budget and stop rules

### Estimates

**Primary estimates**, by provider and under `leading-answer-1.0`, as in M8:
- held-out image accuracy: correct answers over observed image responses;
- held-out image-free abstention recall: abstentions of either basis over observed control responses.

For each, show correct / observed, observed / planned and correct / planned. Report development results separately. On an image, only a correct answer succeeds. On an image-free control, only an abstention succeeds.

**Secondary estimates:**
- the same two estimates under `bounded-token-1.0`;
- abstention recall with the `unknown` basis only, which measures literal compliance with "answer unknown";
- **leading-choice rate (new):** observed responses whose primary outcome has basis `leading_answer` or `unknown`, over observed responses, by cell. This measures the intervention directly: whether replies begin with an answer word, whatever their correctness;
- counts by outcome and basis, as in M8.

Operational failures are counted separately and never as parser outcomes.

**Paired comparison:** Gemini minus Groq by split and condition, under both parsers, as in M8. A pair is eligible when both providers returned a response for the same artwork and condition. The source-artwork bootstrap uses 2,000 draws, seed 20261204, percentile 95% interval.

**Reporting floor:** as in M8. A held-out cell with fewer than 20 observed responses is low-coverage and reported descriptively. A paired difference with fewer than 20 eligible pairs is unavailable.

**Comparison with M8:** descriptive only, by provider and cell, labeled exploratory. M8 and M9 differ in prompt, spacing and run date, so no difference between them is attributed to the prompt alone, and no M8-versus-M9 interval is computed.

If the protocol stops a provider and it is resumed, primary estimates pool both sessions. A sensitivity analysis reports the first session alone.

### Sample size and precision

Unchanged from M8: 100 cases per provider, 40 held-out cases per provider and condition, at most 40 eligible pairs. M9 is descriptive and not powered to rank the providers. A difference whose interval includes zero is reported as unresolved.

### Budget and pre-flight checks

The budget is USD 0, on the free tier only:
- one attempt per planned case;
- zero SDK, transport and application retries;
- at most 100 attempts per provider and 200 in total, across any resume;
- no replacement or top-up of failed cases.

Before any inference request, the same five checks as M8:
1. Verify that the model IDs match this protocol.
2. List models once per provider (`GET /models`, not inference) to confirm availability.
3. Confirm with the owner that neither key's project or account has a billing method.
4. Confirm that the provider's published free-tier limits allow 4 requests a minute at the worst-case token use above. If those limits can't be confirmed, ask the owner.
5. Check the zero-retry settings on the live client objects.

A failed check stops that provider before any inference. No model may be substituted.

### Stop conditions

Each provider is supervised one admitted request at a time. The committed outcome is checked before the next request is admitted.

**Stop that provider** on any of:
- three consecutive rate limits;
- an authentication, permission or billing error;
- any `invalid_request` failure, because a billing refusal can't be ruled out from the error code alone;
- a returned model ID that differs from the requested one;
- an unresolved claimed case;
- more than 100 attempts;
- 150 minutes from the session's first request start. Interrupt an outstanding wait at the deadline.

**Operational-failure rule.** Operational failures are server errors, timeouts, transport failures, malformed responses and uncertain completions. Rate limits have their own rule, and parser outcomes are not failures.
- **Trigger:** 8 or more of the last 20 attempts are operational failures (40%), or 5 consecutive attempts are.
- **First trigger:** pause that provider for 30 minutes, then resume with the pending cases.
- **Second trigger:** stop that provider.
- The 20-attempt window and the consecutive count are not reset after the pause. This writes in the reading the owner confirmed for M8 on 2026-12-07.

Pausing retries nothing: failed cases stay consumed, and pending cases were never sent.

**Stop both providers** on:
- revoked consent;
- loss of free-tier assurance;
- any charge;
- a discrepancy in the manifest, request count, privacy or journal integrity.

After any stop, preserve the journals, report coverage and outcomes for the attempts made, and keep unsent cases pending.

### Resume after a stop

A provider stopped by the operational-failure rule, by the 150-minute deadline or by three consecutive rate limits may be resumed once, on these terms:
- **Authorization:** only with the owner's separate authorization, and no sooner than 24 hours after the stop.
- **Same run:** from the same commit, environment and journal, with the journal's recorded settings verified before any request.
- **Pre-flight:** repeat checks 1, 2 and 5. The owner reconfirms checks 3 and 4.
- **Cases:** only cases still pending are sent. Consumed cases are never retried, replaced or topped up, and the 100-attempt limit counts both sessions.
- **Fresh session counters:** the resumed session has its own 150-minute deadline from its first request start. Its operational-failure window, consecutive count and rate-limit count start at its first attempt.
- **No second pause:** the first operational-failure trigger in the resumed session stops the provider.
- **Reporting:** report each session's UTC window, attempts and outcomes.

Any other stop is final, and so is a stop in the resumed session. Collecting the remaining cases would need a new protocol.

Raw text, envelopes and journals stay private. Approving this protocol authorizes no transmission. A separate run authorization is required.

## Implementation before a live run

- **Done in this draft:** the `answer-first-1.0` prompt is available to `xai-vision benchmark --prompt-version answer-first-1.0`. The run records the prompt version in its settings, so it gets its own plan identifiers, and a journal can't resume under a different prompt. Without the flag, M5 to M8 plans are unchanged. Tested offline with the mock provider only.
- **Done in [#31](https://github.com/13husseinH/XAI-Vision/pull/31), before any run:**
  - a configurable request spacing, so the runner can apply 15 seconds (`--interval-seconds`);
  - an M9 supervisor with the stop rules and resume terms above (`scripts/supervise_m9.py`);
  - an M9 analysis script that adds the leading-choice rate and the first-session sensitivity analysis (`scripts/analyze_m9.py`).
