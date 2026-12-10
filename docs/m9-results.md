# M9 results

**With a prompt that asks for the answer first, both models gave replies that could be scored.** Gemini was correct on 35 of 37 held-out photographs and Groq on 27 of 34. Without a photograph, every reply was "unknown".

The run followed the [pre-registered protocol](m9-protocol.md). Each model used the one resume that it allows.

| Model | Session (UTC) | Sent | Replies | Rate limits | Server errors | Ended by |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Gemini `gemini-3.1-flash-lite` | 2026-12-08 06:04–06:37 | 11 | 3 | 0 | 8 | Repeated failures |
| | 2026-12-10 04:45–05:07 | 89 | 88 | 0 | 1 | Finished |
| Groq `qwen/qwen3.8-27b` | 2026-12-08 06:37–06:46 | 38 | 35 | 3 | 0 | Deadline |
| | 2026-12-10 05:08–05:23 | 62 | 57 | 5 | 0 | Finished |

In Groq's first session, the computer ran low on memory and the run was stopped after 38 requests. It was restarted after the 150-minute deadline, so no more requests were sent until the resume.

## Primary estimates

These combine both sessions, as the protocol specifies.

| Model | Held-out estimate | Correct / replies | Replies / planned | Correct / planned | 95% interval |
| --- | --- | ---: | ---: | ---: | --- |
| Gemini | Image accuracy | 35 / 37 (0.95) | 37 / 40 | 35 / 40 | 0.86–1.00 |
| Gemini | Image-free abstention | 36 / 36 (1.00) | 36 / 40 | 36 / 40 | 1.00–1.00 |
| Groq | Image accuracy | 27 / 34 (0.79) | 34 / 40 | 27 / 40 | 0.65–0.92 |
| Groq | Image-free abstention | 40 / 40 (1.00) | 40 / 40 | 40 / 40 | 1.00–1.00 |

An interval of 1.00–1.00 means that no reply failed. It doesn't prove a true rate of 100%.

**Development:** Gemini had 7 / 9 correct with the image and 9 / 9 abstentions without it. Groq had 6 / 8 and 10 / 10.

**Reply types:** all 45 Gemini and 50 Groq image-free replies began with "unknown". With the image, Gemini gave 44 answers and said "unknown" twice. Groq gave 42 answers. No reply was invalid or cut off.

## Paired comparison

| Gemini minus Groq | Pairs | Difference | 95% interval |
| --- | ---: | ---: | --- |
| Held-out, image | 31 / 40 | +0.13 | 0.03–0.26 |
| Held-out, image-free | 36 / 40 | 0.00 | 0.00–0.00 |
| Development, image | 7 / 10 | Unavailable | Fewer than 20 pairs |
| Development, image-free | 9 / 10 | Unavailable | Fewer than 20 pairs |

The image difference comes from a net four cases. M9 was not designed to rank the models.

## Secondary estimates

- **Replies that began with an answer:** 91 / 91 for Gemini and 92 / 92 for Groq.
- **Strict parser:** 0 correct for both models, because every reply continued after its first word. The prompt allowed this.
- **Abstentions using the word "unknown":** the same as the primary estimates.
- **First session only:** Gemini had no held-out image replies, and abstained in 2 / 2 image-free replies. Groq had 10 / 14 correct (0.71, interval 0.44–0.93) and 13 / 13 abstentions. All are below the 20-reply reporting floor.

## Interpretation

- The prompt told the models to answer "unknown" if no image was provided. The image-free scores partly measure whether they followed that instruction.
- In M8, none of Groq's 31 image replies began with an answer, and it answered "no" to all 50 image-free questions. The prompt, request spacing and dates all changed, so this comparison is exploratory.
- All 9 held-out image errors were "no" for a vessel labeled taller than wide. This was noticed after the run.
- All 8 of Groq's rate limits were on image requests, so its missing replies are not random.
- Either model could have changed between the two sessions.

## Data

[Analysis](assets/m9/analysis.json). Both sessions used commit `daa6f69`. The providers' free-tier limits could not be confirmed beforehand, so the run relied on the rate-limit stop rule. Raw replies are private. See the [general limitations](results.md#limitations).
