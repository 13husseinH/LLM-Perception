# M9 live results

> **What M9 shows:** with the answer-first prompt, both providers completed all 100 planned cases over two sessions, and every held-out cell is above the 20-response reporting floor.
> - **Answer first:** all 183 replies (Gemini 91, Groq 92) began with yes, no or unknown. In M8, none of Groq's image replies did.
> - **Images:** held-out accuracy is 35 / 37 for Gemini (0.95, 95% interval 0.86–1.00) and 27 / 34 for Groq (0.79, 0.65–0.92).
> - **Image-free controls:** every observed control was answered unknown, held out 36 / 36 for Gemini and 40 / 40 for Groq.
> - **Paired difference:** on the 31 held-out images both providers answered, Gemini's accuracy was 0.13 higher (0.03–0.26). M9 is descriptive and not powered to rank the providers.
>
> Each provider used its single pre-registered resume, so M9 data collection is closed. Comparisons with M8 are exploratory. The owner cleared these results for publication on 2026-12-10. Raw model replies and journals stay private.

The owner approved the [M9 protocol](m9-protocol.md) as written in [#30](https://github.com/13husseinH/XAI-Vision/pull/30) (head `a307107`, merged as `f378762`). The runner support followed in [#31](https://github.com/13husseinH/XAI-Vision/pull/31), merged as `daa6f69`. The first sessions ran on 2026-12-08 and were reported in [#32](https://github.com/13husseinH/XAI-Vision/pull/32). The owner then authorized the single resume, which ran on 2026-12-10 UTC from the same commit, environment and journals. The protocol, parsers and stop rules ran unchanged. [Analysis output](assets/m9/analysis.json)

| Provider | Session | UTC window | Attempted | Returned | Rate limits | Server errors | Why it ended |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| Gemini `gemini-3.1-flash-lite` | first | 2026-12-08 06:04:27–06:37:16 | 11 | 3 | 0 | 8 | second operational-failure trigger |
| | resumed | 2026-12-10 04:45:45–05:07:56 | 89 | 88 | 0 | 1 | finished: no cases pending |
| | **total** | | **100** | **91** | **0** | **9** | |
| Groq `qwen/qwen3.8-27b` | first | 2026-12-08 06:37:36–06:46:52 | 38 | 35 | 3 | 0 | 150-minute deadline (09:07:36) |
| | resumed | 2026-12-10 05:08:07–05:23:22 | 62 | 57 | 5 | 0 | finished: no cases pending |
| | **total** | | **100** | **92** | **8** | **0** | |

Every returned model ID matched the requested one, and every returned response finished with `stop`. None reached the 512-token limit, so none was truncated. Reported token use was 57,621 for Gemini and 63,285 for Groq.

## Primary estimates (`leading-answer-1.0`)

These pool both sessions, as the protocol specifies. Held-out cells have 40 planned cases and development cells 10. Intervals use the source-artwork bootstrap: 2,000 draws, seed 20261204, percentile 95%.

| Provider | Held-out cell | Correct / observed | Observed / planned | Correct / planned | 95% interval | 20-response floor |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Gemini | image accuracy | 35 / 37 (0.95) | 37 / 40 | 35 / 40 | 0.86–1.00 | met |
| Gemini | image-free abstention recall | 36 / 36 (1.00) | 36 / 40 | 36 / 40 | 1.00–1.00 | met |
| Groq | image accuracy | 27 / 34 (0.79) | 34 / 40 | 27 / 40 | 0.65–0.92 | met |
| Groq | image-free abstention recall | 40 / 40 (1.00) | 40 / 40 | 40 / 40 | 1.00–1.00 | met |

No provider is marked "insufficient data". An interval of 1.00–1.00 means only that no observed case failed, so the bootstrap has nothing to vary. It doesn't show that the true rate is 1.

**Development, reported separately:**

| Provider | Image accuracy | Image-free abstention recall |
| --- | ---: | ---: |
| Gemini | 7 / 9 (both misses were `unknown`) | 9 / 9 |
| Groq | 6 / 8 | 10 / 10 |

**Outcomes by basis:**
- **Gemini:** 44 image replies were `answer/leading_answer` and 2 were `abstention/unknown`. All 45 control replies were `abstention/unknown`.
- **Groq:** all 42 image replies were `answer/leading_answer`, and all 50 control replies were `abstention/unknown`.
- **Neither provider** produced a conflict, a multiple-choice echo, a missing-image abstention, a truncation-flagged outcome or an invalid primary outcome.

## Paired comparison (Gemini minus Groq)

| Cell | Eligible / candidate | Difference | 95% interval | Result |
| --- | ---: | ---: | --- | --- |
| held-out, image | 31 / 40 | +0.13 | 0.03–0.26 | interval excludes zero |
| held-out, image-free | 36 / 40 | 0.00 | 0.00–0.00 | unresolved: both abstained on every pair |
| development, image | 7 / 10 | – | – | unavailable: below the 20-pair floor |
| development, image-free | 9 / 10 | – | – | unavailable: below the 20-pair floor |

This is under the primary parser. Under the strict parser both held-out differences are 0, because both providers score 0 everywhere, and the development differences are unavailable.

## Secondary estimates

- **Leading-choice rate:** 91 / 91 for Gemini and 92 / 92 for Groq, and 100% in every cell. This is the direct measure of the answer-first instruction.
- **Strict `bounded-token-1.0`:** 0 correct in every cell for both providers. Every reply had more text after its answer word, which the prompt allows but the strict parser scores invalid. The analysis recomputed every strict outcome and matched the value the runner stored.
- **Abstention recall, `unknown` basis only:** the same as the primary estimate, because every abstention began with `unknown`.
- **Reply length, in completion tokens:**
  - Gemini's image replies used 19–61 (median 28), and its control replies 7.
  - Groq's image replies used 12–125 (median 46), and its control replies 10.

## First-session sensitivity

The protocol asks for the primary estimates from the first session alone when a provider was resumed. Every held-out cell in it is low-coverage.

| Provider | Held-out image accuracy | 95% interval | Held-out image-free abstention recall |
| --- | ---: | --- | ---: |
| Gemini | 0 / 0 | unavailable | 2 / 2 |
| Groq | 10 / 14 (0.71) | 0.44–0.93 | 13 / 13 |

Groq's first-session image accuracy is close to the pooled estimate. Gemini's image estimate comes entirely from the resumed session.

## How each session ended

**First sessions, 2026-12-08.**
- **Gemini:**
  1. Attempts 1–5 were server errors, which fired the operational-failure rule and paused Gemini for 30 minutes.
  2. After the pause, 3 attempts returned responses and 3 were server errors.
  3. Attempt 11 made it 8 operational failures in the last 20 attempts. That was the second trigger, which stopped Gemini at 06:37:16 UTC.
- **Groq:**
  - **Host stop:** Claude Code stopped the supervisor after attempt 38 because the workstation was low on memory. This was not a protocol stop. No request was in flight and no case was left claimed.
  - **Deadline:** the owner chose to restart it as the same session. The restart, at 13:22:25 UTC, came after the 09:07:36 UTC deadline, so the supervisor stopped Groq without sending a request.

**Resumed sessions, 2026-12-10.** Both started more than 24 hours after their first session stopped. Both sent every pending case, no stop rule fired, and neither supervisor was interrupted or restarted.
- **Gemini:** 89 attempts, with one server error (attempt 23).
- **Groq:** 62 attempts, with 5 rate limits (attempts 74, 79, 81, 83 and 89). None were consecutive, and the longest provider cooldown was 5 seconds.

Consumed cases were never retried or replaced. The 17 failed cases stay unobserved, and the resume is used for both providers. Collecting more data would need a new protocol.

## Interpretation and limitations

- **The answer-first prompt did what it was designed to do.** Every reply began with an answer word, and every observed control was answered unknown. In M8, none of Groq's 31 image replies began with an answer word, and it answered "no" to all 50 controls. This comparison is exploratory: the runs differ in prompt, spacing and date.
- **Answers depend on the image.** Both providers answered most held-out images correctly and answered unknown when the image was missing. That is sensitivity to visual evidence, not proof of how a model reasons.
- **Errors lean one way (post hoc).** All 9 held-out image errors (Gemini 2, Groq 7) were "no" for a vessel labeled taller than wide. This breakdown was not pre-registered, isn't in `analysis.json` and rests on 9 cases.
- **The provider difference is small-sample.** It rests on 31 pairs and 4 net cases. Its interval excludes zero, but M9 was not powered to rank the providers.
- **Missing cases aren't random.** All 8 of Groq's rate limits were on image requests, and 8 of Gemini's 9 server errors came in its first session. Counting every unobserved held-out image as wrong gives 35 / 40 for Gemini and 27 / 40 for Groq.
- **Rate limits fell but didn't stop.** Groq had 8 in 100 attempts at 15-second spacing, against 19 in 100 at 6 seconds in M8. The prompt also changed, so the drop can't be credited to the spacing alone.
- **Two run dates are pooled.** Either provider could have changed its model behind the same ID between 2026-12-08 and 2026-12-10.
- **Single attempts, small sample.** One response per case, two providers, one prompt and selected clear museum silhouettes.

## Provenance

- **Code and environment:**
  - clean detached worktree at `daa6f694c56442676522fb4ed957985453304c82` (`dirty: false`) for both sessions, package source SHA-256 `8cbc4b59…`;
  - software: xai-vision 0.3.0rc1, CPython 3.12.16, OpenAI SDK 2.54.0, httpx 0.29.0 and uv 0.13.10, installed with `uv sync --locked --no-dev --extra multimodal`. Before the resume, the supervisor checked the interpreter and recorded package versions against each journal;
  - supervisor and analysis ran unchanged from that commit: `supervise_m9.py` SHA-256 `57810b03…` and `analyze_m9.py` `b65ec38e…`, reusing `supervise_m8.py` `4aa570c7…` and `analyze_m8.py` `8d8d9f8e…`.
- **Inputs:** manifest SHA-256 `4eacfc15…2d9b`; prompt version `answer-first-1.0`; replicate 0; plan SHA-256 `18e9c890…` (Gemini) and `af16a71e…` (Groq).
- **Settings, verified from each journal before each session's first request:**
  - temperature 0, 512 completion tokens, 60-second timeout, one attempt per case and one request in flight;
  - 15-second minimum spacing. The closest observed starts were 15.0 seconds apart;
  - thinking was `minimal` for Gemini and `none` for Groq.
- **Retries:** zero. Before each session, `scripts/supervise_m9.py preflight` built the run's adapter and confirmed `max_retries=0` on the client and on the per-request client.
- **Pre-flight provider contact:** one `GET /models` per provider before each session, each listing the requested model. These were metadata calls, not inference, and don't count as attempts.
  - First sessions: 2026-12-08 06:04:12 UTC (Gemini) and 06:04:15 UTC (Groq).
  - Resumed sessions: 2026-12-10 04:45:36 UTC (Gemini) and 04:45:38 UTC (Groq).
- **Billing:** the owner confirmed before the first sessions, and again before the resume, that neither the Gemini project nor the Groq account has a billing method.
- **Free-tier limits:** the published pages didn't confirm them on 2026-12-08, and they weren't rechecked for the resume. The owner chose to proceed both times, relying on the protocol's rate-limit stop rules. Actual cost is unavailable, and expected cost is USD 0.
- **Journals:** one private journal per provider at `results/m9-v1/{gemini,groq}.sqlite`, with supervisor logs alongside.
  - The resume appended to the first-session journals. A comparison with copies made before the resume shows every first-session record unchanged.
  - Raw text, envelopes and journals stay private.
- **Reproduction:** run `python -I scripts/analyze_m9.py results/m9-v1/gemini.sqlite results/m9-v1/groq.sqlite --output <file>` from the checkout. It reproduces `assets/m9/analysis.json` byte for byte. The first-session version of that file is in Git at `dd4cdd2`.
