# M9 pre-registered protocol

Registered on 2026-12-08, before the first request. The run took place on 2026-12-08 and 2026-12-10 (UTC). [Results](m9-results.md)

The rules are unchanged from the [registered text](https://github.com/13husseinH/XAI-Vision/blob/f378762/docs/m9-protocol.md), which also explains the reasons for them. "The owner" is the project maintainer.

M9 repeats [M8](m8-protocol.md) with a prompt that asks for the answer first. It also adds more time between requests, and allows one resume after certain stops.

## How these rules were chosen

The prompt and the settings come from the aggregate results published in the [M7 results](m7-results.md), the [M8 results](m8-results.md) and the [M8 analysis output](assets/m8/analysis.json): counts of parser outcomes, finish reasons, rate limits and reported token totals. No M7 or M8 response text, envelope or response export was opened, rescored or used to write the prompt, and the prompt has not been tried on any model. The [synthetic fixtures](#synthetic-fixtures) below are the only replies the prompt and parser were checked against.

Disclosure: the author of this protocol also prepared the M7 and M8 results.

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

## Changes from M8

Everything not listed here is unchanged from the [M8 protocol](m8-protocol.md).

1. **Prompt:** `answer-first-1.0`, as above. This is the intervention M9 tests.
2. **Request spacing: at least 15 seconds between starts, for both providers.**
   - **At 15 seconds,** at most 4 requests start in a minute. Four image requests come to about 6,290 tokens. If the limit counted the full 512-token allowance instead of the tokens used, four would still come to at most about 7,930: each reply counted as 512 tokens instead of the at least 101 that M8 image replies used.
   - Gemini gets the same spacing, so the paired comparison keeps identical settings.
3. **One pre-registered resume after certain stops** ([below](#resume-after-a-stop)).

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
- The 20-attempt window and the consecutive count are not reset after the pause.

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

Raw text, envelopes and journals stay private.
