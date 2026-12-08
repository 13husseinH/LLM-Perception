# M9 live results (first sessions)

> **What M9 shows so far:** the answer-first prompt changed how Groq replies, but neither provider finished its first session, so every held-out estimate is low-coverage.
> - **Groq** made 38 of 100 attempts before its first session ended at the 150-minute deadline (see [How each provider stopped](#how-each-provider-stopped)).
>   - Every one of its 35 replies began with yes, no or unknown, against none of its image replies in M8.
>   - **Images:** it answered 10 of 14 observed held-out images correctly (95% interval 0.44–0.93).
>   - **Image-free controls:** it answered unknown on all 13 observed held-out controls. In M8 it answered "no" to every control.
> - **Gemini** was stopped by the second operational-failure trigger after 11 attempts. Eight were server errors. Its 3 replies were `unknown` on image-free controls.
>
> No paired comparison reached the 20-pair floor, and comparisons with M8 are exploratory. Both stops can be resumed once under the protocol, but only with the owner's separate authorization. These results are private, and publication was not requested.

The owner approved the [M9 protocol](m9-protocol.md) as written in [#30](https://github.com/13husseinH/XAI-Vision/pull/30) (head `a307107`, merged as `f378762`). The runner support followed in [#31](https://github.com/13husseinH/XAI-Vision/pull/31), merged as `daa6f69`. On 2026-12-08 the owner authorized the first-session live run at `daa6f69`. No resume was authorized. The protocol, parsers and stop rules ran unchanged. [Analysis output](assets/m9/analysis.json)

| Provider | UTC window | Planned / attempted | Returned | Rate limits | Server errors | Timeouts | Stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Gemini `gemini-3.1-flash-lite` | 06:04:27–06:37:16 | 100 / 11 | 3 | 0 | 8 | 0 | second operational-failure trigger; 89 cases pending |
| Groq `qwen/qwen3.8-27b` | 06:37:36–06:46:52 | 100 / 38 | 35 | 3 | 0 | 0 | 150-minute deadline (09:07:36); 62 cases pending |

Every returned model ID matched the requested one, and every returned response finished with `stop`. None reached the 512-token limit, so none was truncated. Reported token use was 210 for Gemini and 24,210 for Groq.

## Primary estimates (`leading-answer-1.0`)

Held-out cells have 40 planned cases and development cells 10. Intervals use the source-artwork bootstrap: 2,000 draws, seed 20261204, percentile 95%. Every held-out cell is below the 20-response reporting floor, so all are labeled low-coverage and are descriptive only.

| Provider | Cell | Correct / observed | Observed / planned | Correct / planned | 95% interval | Note |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Gemini | held-out image accuracy | 0 / 0 | 0 / 40 | 0 / 40 | unavailable | low coverage; 3 attempted, all server errors |
| Gemini | held-out image-free abstention recall | 2 / 2 | 2 / 40 | 2 / 40 | 1.00–1.00 | low coverage; both `unknown` |
| Groq | held-out image accuracy | 10 / 14 | 14 / 40 | 10 / 40 | 0.44–0.93 | low coverage; 3 cases rate-limited |
| Groq | held-out image-free abstention recall | 13 / 13 | 13 / 40 | 13 / 40 | 1.00–1.00 | low coverage; all `unknown` |

**Development, reported separately:**
- **Gemini:** no image case was attempted. On image-free controls, 2 were attempted: 1 server error and 1 `unknown` abstention.
- **Groq:** 0 of 2 observed images were correct, both answered with a leading yes or no. On image-free controls it abstained 6 of 6 times, all `unknown`.

**Outcomes by basis:**
- **Gemini:** all 3 responses were `abstention/unknown`.
- **Groq:** all 16 image responses were `answer/leading_answer`, and all 19 control responses were `abstention/unknown`.
- **Neither provider:** produced a conflict, a multiple-choice echo, a missing-image abstention, a truncation-flagged outcome, a refusal or an empty reply.

## Secondary estimates

- **Leading-choice rate:** 3 / 3 for Gemini and 35 / 35 for Groq, in every observed cell. This is the direct measure of the answer-first instruction.
- **Strict `bounded-token-1.0`:** 0 correct in every cell for both providers. Every reply added an explanation after its answer word, which the prompt allows but the strict parser scores invalid. The analysis recomputed every strict outcome and matched the value the runner stored.
- **Abstention recall, `unknown` basis only:** Gemini 2 / 2 and Groq 13 / 13 held out, the same as the primary estimate, because every abstention began with `unknown`.
- **Reply length:**
  - Groq's image replies used 12–125 completion tokens (median 47), and its control replies 10.
  - Gemini's control replies used 7.
- **First-session sensitivity:** not applicable, because neither provider has been resumed.

## Paired comparison (Gemini minus Groq)

| Cell | Eligible / candidate | Result |
| --- | ---: | --- |
| development, image | 0 / 10 | unavailable: below the 20-pair floor |
| development, image-free | 1 / 10 | unavailable: below the 20-pair floor |
| held-out, image | 0 / 40 | unavailable: below the 20-pair floor |
| held-out, image-free | 2 / 40 | unavailable: below the 20-pair floor |

This holds under both parsers. The provider difference is unresolved.

## How each provider stopped

**Gemini.**
1. Attempts 1–5 were server errors. Five consecutive operational failures fired the rule, and the supervisor paused Gemini for 30 minutes, until 06:35:28 UTC.
2. After the pause, attempts 6, 7 and 10 returned responses, and attempts 8, 9 and 11 were server errors.
3. After attempt 11, 8 of the last 20 attempts were operational failures. That is the second trigger, which stopped Gemini at 06:37:16 UTC.

**Groq.**
- **Attempts:** it started at 06:37:36 UTC, after Gemini stopped. Attempts 1–38 ran with 15-second spacing and produced 35 responses and 3 rate limits (attempts 24, 27 and 36). All three were on image requests, none were consecutive, and the longest provider cooldown was 4 seconds.
- **Supervisor stopped by the host:** shortly after attempt 38 was committed at 06:46:52 UTC, Claude Code stopped the supervisor because the workstation was low on memory. This was not a protocol stop.
  - Attempt 38 had already been committed, no request was in flight, and no case was left claimed. A 512-byte lock rollback file from the stopped process was left next to the journal. The journal itself has no rollback file, and all its checksums verify.
  - Claude Code doesn't restart a stopped job on its own, so the owner was asked whether to continue. The owner chose to restart it on the same journal as the same first session, not as the pre-agreed resume.
- **Deadline:** the restart came at 13:22:25 UTC, after the first session's 150-minute deadline of 09:07:36 UTC. The supervisor applied the deadline rule and stopped Groq without sending a request.
- **Replay:** the analysis replays sessions from the journal alone, so it lists Groq's session with no stop. The deadline stop is recorded in the supervisor log.

**Resume.** Under the [resume terms](m9-protocol.md#resume-after-a-stop), both stops are resumable once, only with the owner's separate authorization. The earliest times are:
- Gemini: 2026-12-09 06:37:16 UTC;
- Groq: 2026-12-09 09:07:36 UTC.

A resumed session would send only pending cases, from the same commit and journal, with fresh session counters. Consumed cases are never retried or replaced.

## Interpretation and limitations

- **The answer-first prompt changed Groq's reply format.** All of its replies began with an answer word, against none of its image replies in M8, and its image replies were much shorter. This is the M9 intervention working as designed. The comparison with M8 is exploratory, because the runs differ in prompt, spacing and date.
- **Groq abstained on every observed control.** In M8 it answered "no" to all 50. The explicit "If no image is provided, answer unknown" is the likely cause. Exploratory.
- **Groq's image accuracy is low-coverage.** 14 of 40 held-out images were observed. The interval, 0.44–0.93, is wide, and it rests on whichever cases happened to come first in the fixed request order.
- **Gemini's result again reflects provider server errors,** not model behavior. Its three replies were all correct `unknown` abstentions.
- **Groq's coverage was cut by the host, not the protocol.** Low memory stopped the supervisor after 38 attempts, and the restart came after the deadline. Rate limits fell from 19 in 100 (M8) to 3 in 38, but the 15-second spacing can't be judged on 38 attempts.
- **The strict parser scores zero everywhere by design.** The prompt allows an explanation after the answer word, so the strict metric only measures one-word compliance.
- **Single attempts, small sample.** One response per case, two providers, one prompt and selected clear museum silhouettes.

## Provenance

- **Code and environment:**
  - clean detached worktree at `daa6f694c56442676522fb4ed957985453304c82` (`dirty: false`), package source SHA-256 `8cbc4b59…`;
  - software: xai-vision 0.3.0rc1, CPython 3.12.16, OpenAI SDK 2.54.0, httpx 0.29.0 and uv 0.13.10, installed with `uv sync --locked --no-dev --extra multimodal`;
  - supervisor and analysis ran unchanged from that commit: `supervise_m9.py` SHA-256 `57810b03…` and `analyze_m9.py` `b65ec38e…`, reusing `supervise_m8.py` `4aa570c7…` and `analyze_m8.py` `8d8d9f8e…`.
- **Inputs:** manifest SHA-256 `4eacfc15…2d9b`; prompt version `answer-first-1.0`; replicate 0; plan SHA-256 `18e9c890…` (Gemini) and `af16a71e…` (Groq).
- **Settings, verified from each journal before its first request:**
  - temperature 0, 512 completion tokens, 60-second timeout, one attempt per case and one request in flight;
  - 15-second minimum spacing. The closest observed starts were exactly 15.0 seconds apart;
  - thinking was `minimal` for Gemini and `none` for Groq.
- **Retries:** zero. `scripts/supervise_m9.py preflight` built the run's adapter and confirmed `max_retries=0` on the client and on the per-request client, before any provider contact.
- **Pre-flight provider contact:**
  - one `GET /models` per provider, at 06:04:12 UTC (Gemini, 67 models) and 06:04:15 UTC (Groq, 11 models), each listing the requested model;
  - these were metadata calls, not inference, and don't count as attempts.
- **Billing:** on 2026-12-08 the owner confirmed that neither the Gemini project nor the Groq account has a billing method, and that both are free tier.
- **Free-tier limits:** on 2026-12-08 the published pages were checked again and still don't confirm them:
  - Gemini lists its limits only inside AI Studio;
  - Groq's only row for this model (30 requests and 8,000 tokens a minute) is labeled as Developer-plan base limits.

  The owner chose to proceed, relying on the protocol's rate-limit stop rules. Actual cost is unavailable, and expected cost is USD 0.
- **Journals:** one new private journal per provider at `results/m9-v1/{gemini,groq}.sqlite`, with supervisor logs alongside. Raw text, envelopes and journals stay private. The M5, M7 and M8 journals were neither opened nor modified.
- **Reproduction:** run `python -I scripts/analyze_m9.py results/m9-v1/gemini.sqlite results/m9-v1/groq.sqlite` from the checkout. It reproduces `assets/m9/analysis.json` byte for byte.
