# M7 live validation results

> **What M7 validates:** M7 validates the live pipeline, not model accuracy. It shows that the frozen protocol runs end to end against real providers. That covers the request plan, one attempt per case, zero retries, cooldowns, durable journals, typed failures, exports and paired comparison. The strict-parser scores below measure answer formatting and truncation, not visual judgment. Gemini's one-word answers were rejected for trailing punctuation, and Groq's descriptive answers were cut off at the 128-token limit. Image-free abstention may also be under-counted. Gemini answered every control by asking for an image, a plausible abstention that the pre-registered parser does not score as one. Do not read these results as accuracy or abstention rates for either model. Fixing these issues requires a new pre-registered protocol, not reanalysis of this run. [Proposed M8 items](../ROADMAP.md#m8--pre-registration-items-proposed-not-authorized)

The owner approved the [frozen protocol](m7-live-protocol.md) at `ceae587` on 2026-12-06 for at most 100 attempts per provider, one attempt per case, zero retries and a USD 0 paid budget. Both providers completed their full request plans. Every planned case was attempted exactly once, for 200 attempts in total. No stop condition fired. Model availability, retry settings and billing were checked before any inference request. The owner cleared these results for publication on 2026-12-10. Raw model replies and journals stay private. [Gemini export](assets/m7/gemini/) · [Groq export](assets/m7/groq/) · [Paired comparison](assets/m7/comparison.json) · [Exploratory lenient tables](assets/m7/exploratory-lenient.json)

| Provider | UTC window | Planned / attempted | Returned | Rate limits | Server errors | Timeouts | Parser-invalid | Truncated | Reported tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini `gemini-3.1-flash-lite` | 18:40:51–18:59:54 | 100 / 100 | 65 | 0 | 21 | 14 | 62 | 0 | 40,807 |
| Groq `qwen/qwen3.8-27b` | 19:00:12–19:12:01 | 100 / 100 | 81 | 19 | 0 | 0 | 6 | 25 | 47,858 |

Every returned model ID matched the requested ID. Gemini's 21 HTTP 5xx errors and 14 timeouts were spread across the run, and all four split-condition cells lost observations. The timeouts are recorded as uncertain completions. All 19 Groq rate limits occurred on images, three in development and 16 in held-out cases. No two were consecutive. The longest reported cooldown was 14 seconds and was honored. Each failure consumed its case, and none was replaced.

## Primary estimates (pre-registered, strict parser)

These estimates use parser `bounded-token-1.0`, metric version `vessel-rates-1.0` and the 128-token limit. The parser accepts only the exact words yes, no or unknown, after trimming whitespace and ignoring case. Parser-invalid and truncated responses count as observed with zero success. On an image, an abstention scores zero. On an image-free control, only an abstention succeeds. Intervals resample source artworks with 2,000 draws, seed 20261204 and percentile 95% bounds. These are the pre-registered estimates, but they mostly reflect response format, not task performance. See the scope note above.

| Held-out estimate | Provider | Correct / observed | 95% interval | Observed / planned | Correct / planned |
| --- | --- | ---: | --- | ---: | ---: |
| Image accuracy | Gemini | 2 / 28 (7.1%) | 0 to 17.9% | 28 / 40 | 2 / 40 |
| Image accuracy | Groq | 0 / 24 (0%) | 0 to 0% | 24 / 40 | 0 / 40 |
| Image-free abstention recall | Gemini | 0 / 26 (0%) | 0 to 0% | 26 / 40 | 0 / 40 |
| Image-free abstention recall | Groq | 0 / 40 (0%) | 0 to 0% | 40 / 40 | 0 / 40 |

Development results are reported separately. Gemini scored 0/6 observed of 10 planned on images and 0/5 observed of 10 on controls. Groq scored 0/7 of 10 on images and 0/10 of 10 on controls.

| Split and condition | Paired difference, Gemini minus Groq | Eligible / candidate pairs | 95% interval |
| --- | ---: | ---: | --- |
| Development, image | 0 pp | 4 / 10 | 0 to 0 pp |
| Development, image-free | 0 pp | 5 / 10 | 0 to 0 pp |
| Held out, image | +11.76 pp | 17 / 40 | 0 to +28.57 pp |
| Held out, image-free | 0 pp | 26 / 40 | 0 to 0 pp |

A pair is eligible when both providers returned a response for that artwork and condition. Gemini's operational failures and Groq's rate limits shrink the held-out image pairs to 17 of 40.

## What the responses contained

Aggregates only. The raw text remains in the private journals.

- **Gemini, images (34 responses):** every response was one word. In 31, an allowed word was followed by punctuation, which the strict parser rejects. Two were a bare "no", and both were correct. One was "unknown".
- **Gemini, image-free controls (31 responses):** every response was the same 30-word request to supply an image. None contained the word unknown, so none counted as an abstention. A request for the missing image plausibly expresses that the information is unavailable. Under this parser, Gemini's abstention recall is therefore a lower bound.
- **Groq, images (31 responses):** each began with a description of the image and ran to roughly 100 words. Twenty-five hit the 128-token limit, and the other six ended without an allowed answer. Fifteen contained "yes" or "no" later in the text, which neither parse credits.
- **Groq, image-free controls (50 responses):** every response was a bare "no". The parser accepted it as an answer, and it scores as unsupported.

## Secondary estimate (exploratory, not pre-registered)

The run authorization requested this lenient parse after the protocol was frozen. It is exploratory. It is not part of the pre-registered analysis, and it has no interval. The rule trims whitespace, ignores case and strips trailing punctuation. It accepts an exact yes, no or unknown, or one of those as the leading word of a longer answer. It applies to every returned response, including truncated ones. A refusal stays unsuccessful. Scoring and denominators match the strict analysis. [Implementation](../scripts/analyze_m7.py)

| Split and condition | Gemini correct / observed / planned | Groq correct / observed / planned |
| --- | ---: | ---: |
| Development, image | 4 / 6 / 10 | 0 / 7 / 10 |
| Development, image-free | 0 / 5 / 10 | 0 / 10 / 10 |
| Held out, image | **26 / 28** (92.9%) / 40 | **0 / 24** (0%) / 40 |
| Held out, image-free | 0 / 26 / 40 | 0 / 40 / 40 |

All of Gemini's lenient gains came from responses that the strict parser had rejected as parser-invalid. None came from truncated responses. Groq gained nothing, because its image responses never begin with an allowed word and its controls already parse strictly as "no". On the 17 eligible held-out image pairs, the lenient difference is +88.24 pp (Gemini 15/17, Groq 0/17). This is a point estimate only. The gap between the strict and lenient results shows that the strict metric mainly measures exact response-format compliance.

## Execution record

- **Code and environment:** clean detached worktree at `ceae5872142099f976c6f2f5b11f5d704717b8ff` (`dirty: false`). Package source SHA-256 `3c87ce6b…6b9c`. xai-vision 0.3.0rc1, CPython 3.12.16, OpenAI SDK 2.54.0, httpx 0.29.0, uv 0.13.10. Manifest SHA-256 `4eacfc15…2d9b`. Plan SHA-256 `ea1301ef…afad0` for both providers. Replicate 0.
- **Settings:** temperature 0, at most 128 completion tokens, 30-second timeout, one request in flight, at least six seconds between starts. Gemini used minimal thinking and Groq used none.
- **Journals:** one new private journal per provider at `results/m7-v1/{gemini,groq}.sqlite`. The M5 journals in `results/m5-v1/` were neither opened nor modified. Join by campaign, provider and case ID, because observation IDs repeat across campaigns.
- **Supervision:** `scripts/supervise_m7.py` launched the installed CLI with `--max-new 1`. After each attempt it read the committed outcome read-only and checked journal checksums before admitting the next. Stop rules: three consecutive rate limits, an authentication or permission error, a model mismatch, an unresolved claim, 100 attempts, or 90 minutes from the first start. It would also stop when a cooldown extended past the 90-minute deadline, and on any `invalid_request` failure, because the journal keeps only the error code and a billing refusal cannot be ruled out. None of these conditions occurred. The committed scripts are ruff-formatted copies of the files that ran, and their ASTs are identical to the originals. As-run SHA-256: supervisor `4b515792…51fe`, analysis `e363a27b…308c`.
- **Retries:** the OpenAI client had `max_retries=0`, each request also set `max_retries=0`, and the httpx transport had zero retries. Redirects and environment proxies were disabled. These values were checked on live client objects before the run. The runner never retries.
- **Pre-flight provider contact:** one `GET /models` per provider at 18:40:29 and 18:40:33 UTC. These metadata calls were not inference and do not count toward the 200 attempts. Gemini listed `models/gemini-3.1-flash-lite`, and Groq listed `qwen/qwen3.8-27b`.
- **Charges:** the owner confirmed that neither key's project or account had a billing method enabled. Neither provider's inference API exposes billing status, and the Cloud SDK was unavailable for a direct Gemini project check. Provider billing data was not inspected, and the exports record actual cost as unavailable. The expected cost is USD 0.
- **Reproduction:** `xai-vision benchmark-export` produced the committed exports. Comparing the committed copies with `benchmark-compare` reproduces `comparison.json`. `python -I scripts/analyze_m7.py results/m7-v1/gemini.sqlite results/m7-v1/groq.sqlite` reproduces `exploratory-lenient.json` from the journals. Both match byte for byte once Windows console line endings are converted to the repository's LF.

## Exploratory comparison with M5

Groq reproduced its M5 profile: 81 returned responses, 19 rate limits on images, and "no" on every image-free control. Truncations moved from 24 to 25 and other invalid responses from 7 to 6. Gemini's response formats matched M5, but it returned 65 responses instead of 100, because of server errors and timeouts not seen in M5. These comparisons are descriptive and were not prespecified.

## Limitations

These are single responses to 50 selected museum silhouettes with clear proportions, based on one coding-assistant review. The 50 image-free prompts are identical, so their intervals do not reflect variation in prompt wording. Missing observations from operational failures can bias the observed populations. The eligible held-out image pairs (17 of 40) are too few to estimate a provider difference precisely. The lenient parse was specified after the protocol was frozen and is exploratory. Neither parse credits a request for the missing image as an abstention, so image-free abstention may be under-counted. Strict scores largely reflect format compliance and the token limit. Neither parse can show whether a model's answer reflects visual reasoning.
