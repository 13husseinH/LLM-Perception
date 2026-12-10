# M8 live results

> **What M8 shows:** neither provider yields a usable accuracy estimate.
> - **Gemini** was stopped by the protocol's operational-failure rule after 8 of 100 attempts. Six were server errors and one was a timeout, so it returned one response. Its estimates are unavailable or low-coverage.
> - **Groq** completed all 100 attempts:
>   - **Images:** none of its 31 image responses began with yes, no or unknown, so the pre-registered parser scored every one invalid. Its 0% held-out image accuracy reflects reply format, not visual judgment.
>   - **Image-free controls:** it answered "no" to all 50 instead of abstaining, so its abstention recall is 0 of 40 held-out controls.
>
> No paired comparison reached the 20-pair floor. The owner cleared these results for publication on 2026-12-10. Raw model replies and journals stay private.

The owner approved the [M8 protocol](m8-protocol.md) as written in [#27](https://github.com/13husseinH/XAI-Vision/pull/27) (head `b1005a0`, merged as `f5683e9`), and authorized this run on 2026-12-07 at `d319b46`, which added the runner support in [#28](https://github.com/13husseinH/XAI-Vision/pull/28). The protocol, parsers and stop rules ran unchanged. [Analysis output](assets/m8/analysis.json)

| Provider | UTC window | Planned / attempted | Returned | Rate limits | Server errors | Timeouts | Stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Gemini `gemini-3.1-flash-lite` | 18:11:25–18:43:27 | 100 / 8 | 1 | 0 | 6 | 1 | second operational-failure trigger; 92 cases pending |
| Groq `qwen/qwen3.8-27b` | 18:43:42–18:55:31 | 100 / 100 | 81 | 19 | 0 | 0 | finished |

Every returned model ID matched the requested one. Every returned response finished with `stop`. None reached the 512-token limit, so no reply was truncated. Reported token use was 76 for Gemini and 48,841 for Groq.

## Primary estimates (`leading-answer-1.0`)

Held-out cells have 40 planned cases and development cells 10. Intervals use the source-artwork bootstrap: 2,000 draws, seed 20261204, percentile 95%.

| Provider | Cell | Correct / observed | Observed / planned | Correct / planned | 95% interval | Note |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Gemini | held-out image accuracy | 0 / 0 | 0 / 40 | 0 / 40 | unavailable | low coverage; no responses |
| Gemini | held-out image-free abstention recall | 1 / 1 | 1 / 40 | 1 / 40 | unavailable (one source image) | low coverage; descriptive only |
| Groq | held-out image accuracy | 0 / 24 | 24 / 40 | 0 / 40 | 0.00–0.00 | all 24 responses invalid (`no_leading_choice`) |
| Groq | held-out image-free abstention recall | 0 / 40 | 40 / 40 | 0 / 40 | 0.00–0.00 | all 40 answered "no" |

**Development, reported separately:**
- **Gemini:** observed nothing on images (0 of 10 attempted) and nothing on image-free controls (2 attempted, both server errors).
- **Groq:** 0 of 7 observed images were correct; all 7 were invalid (`no_leading_choice`), and 3 image cases were rate-limited. On image-free controls it abstained 0 of 10 times, answering "no" to all 10.

**Outcomes by basis:**
- **Gemini:** its one response was an image-free control, classified as an abstention with basis `missing_image`.
- **Groq:** all 31 image responses were `invalid/no_leading_choice`, and all 50 control responses were `answer/leading_answer` with the answer "no".
- **Neither provider:** produced a conflict, a multiple-choice echo, a truncation-flagged answer or abstention, or a missing-image abstention on an image request.

## Secondary estimates

- **Strict `bounded-token-1.0`:**
  - Gemini's one response was strict-invalid, so its held-out abstention recall is 0 / 1.
  - Groq's strict results equal its primary results in every cell: 0 / 24 and 0 / 40 held out.
  - The analysis recomputed every strict outcome and matched the value the runner stored.
- **Abstention recall, `unknown` basis only:** Gemini 0 / 1 and Groq 0 / 40 held out. Gemini's one abstention cited the missing image rather than answering `unknown`.

## Paired comparison (Gemini minus Groq)

A pair is eligible when both providers returned a response for the same artwork and condition.

| Cell | Eligible / candidate | Result |
| --- | ---: | --- |
| development, image | 0 / 10 | unavailable: below the 20-pair floor |
| development, image-free | 0 / 10 | unavailable: below the 20-pair floor |
| held-out, image | 0 / 40 | unavailable: below the 20-pair floor |
| held-out, image-free | 1 / 40 | unavailable: below the 20-pair floor |

This holds under both parsers. The provider difference is unresolved.

## How each provider stopped

**Gemini.**
1. Attempts 1–7 produced five server errors, one 60-second timeout (an uncertain completion) and one response. The last five attempts were consecutive operational failures, so the operational-failure rule fired after attempt 7.
2. The supervisor paused Gemini for 30 minutes, until 18:43:22 UTC.
3. Attempt 8 started at 18:43:24 and returned another server error. The last five attempts were still all operational failures, so the rule fired a second time and stopped Gemini.

The 92 unsent cases stay pending in the journal. Continuing Gemini needs the owner's decision and must not top up or replace the 8 consumed cases.

**Groq.**
- It completed its plan. All 19 rate limits fell on image requests, 3 in development and 16 held out. No two were consecutive.
- The longest provider cooldown was 15 seconds, and it was honored.
- Request starts were never closer than six seconds apart.

## Failure-window decision

On 2026-12-07 the owner confirmed the literal reading of the operational-failure rule: the 20-attempt window and the consecutive count are not reset after the 30-minute pause. The decision was recorded in [#28](https://github.com/13husseinH/XAI-Vision/pull/28) before this run, and the protocol text is unchanged.

It decided Gemini's outcome. Attempt 8 fired the rule a second time only because the pre-pause failures stayed in the count. Had the count restarted after the pause, one server error wouldn't have triggered it, and Gemini would have continued.

## Interpretation and limitations

- **Groq's image accuracy measures format.** Its image replies ran 101–245 completion tokens (median 145) and didn't open with an answer word. `leading-answer-1.0` reads only the start of a reply, by design, and the protocol forbids reclassifying replies within M8. Whether the replies state an answer later wasn't examined. A parser that looks further, or a prompt that asks for the answer first, would need a new pre-registered protocol.
- **Groq's controls show no abstention.** Each image-free reply was a two-token "no", an unsupported answer under the protocol. It matches what Groq did in M7. That comparison is exploratory.
- **Gemini's result reflects a provider outage**, not model behavior. One response can't support an estimate.
- **Higher limits didn't change Groq's return count.** The 512-token limit and 60-second timeout removed truncation, which was the main M7 format failure for Groq. Groq returned the same number of responses as in M7, with all its rate limits on images.
- **Single attempts, small sample.** One response per case, 40 held-out cases per cell, two providers, one prompt and selected clear museum silhouettes.

## Provenance

- **Code and environment:** clean detached worktree at `d319b467e8dd2e6b0b7434207fba51238ede7abb` (`dirty: false`), package source SHA-256 `c4ded218…`. Software: xai-vision 0.3.0rc1, CPython 3.12.16, OpenAI SDK 2.54.0, httpx 0.29.0 and uv 0.13.10. The supervisor and analysis ran unchanged from that commit (SHA-256 `4aa570c7…` and `8d8d9f8e…`).
- **Inputs:** manifest SHA-256 `4eacfc15…2d9b`; replicate 0; plan SHA-256 `bd963f31…` (Gemini) and `00b5b262…` (Groq).
- **Settings, verified from each journal before its first request:** temperature 0, 512 completion tokens, 60-second timeout, six-second minimum spacing, one attempt per case and one request in flight. Thinking was `minimal` for Gemini and `none` for Groq.
- **Retries:** zero. `scripts/supervise_m8.py preflight` built the run's adapter and confirmed `max_retries=0` on the client and on the per-request client, before any provider contact.
- **Pre-flight provider contact:**
  - One `GET /models` per provider, at 18:11:11 UTC (Gemini, 67 models) and 18:11:13 UTC (Groq, 11 models). Both listed the requested model.
  - These were metadata calls, not inference, and don't count as attempts.
- **Billing:** on 2026-12-07 the owner confirmed that neither the Gemini project nor the Groq account has a billing method, and that both are free tier.
- **Free-tier limits:** couldn't be confirmed from published pages. The owner chose to proceed and rely on the protocol's rate-limit stop rules. Actual cost is unavailable, and expected cost is USD 0.
- **Journals:** one new private journal per provider at `results/m8-v1/{gemini,groq}.sqlite`, with supervisor logs alongside. Raw text, envelopes and journals stay private. The M5 and M7 journals were neither opened nor modified.
- **Reproduction:** run `python -I scripts/analyze_m8.py results/m8-v1/gemini.sqlite results/m8-v1/groq.sqlite` from the checkout. It reproduces `assets/m8/analysis.json` once Windows line endings are converted to LF.
