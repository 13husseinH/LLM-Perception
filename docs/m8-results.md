# M8 results

**M8 gave no usable accuracy estimate for either model.** Provider failures stopped Gemini after 8 of 100 requests. Groq finished, but none of its replies about photographs began with an answer, so the parser scored them all as invalid.

The run followed the [pre-registered protocol](m8-protocol.md) on 2026-12-07.

| Model | Sent / planned | Replies | Rate limits | Server errors | Timeouts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gemini `gemini-3.1-flash-lite` | 8 / 100 | 1 | 0 | 6 | 1 |
| Groq `qwen/qwen3.8-27b` | 100 / 100 | 81 | 19 | 0 | 0 |

## Primary estimates

| Model | Held-out estimate | Correct / replies | Replies / planned | Correct / planned | 95% interval |
| --- | --- | ---: | ---: | ---: | --- |
| Gemini | Image accuracy | 0 / 0 | 0 / 40 | 0 / 40 | Unavailable |
| Gemini | Image-free abstention | 1 / 1 | 1 / 40 | 1 / 40 | Unavailable |
| Groq | Image accuracy | 0 / 24 | 24 / 40 | 0 / 40 | 0.00–0.00 |
| Groq | Image-free abstention | 0 / 40 | 40 / 40 | 0 / 40 | 0.00–0.00 |

Both Gemini estimates are below the 20-reply reporting floor.

**Development:** Gemini returned no replies. Groq had 0 correct of 7 image replies and 0 abstentions in 10 image-free replies.

**Reply types:** Gemini's one reply said that the image was missing, which counts as an abstention. All 31 of Groq's image replies were invalid because they didn't start with an answer (`no_leading_choice`). All 50 of its image-free replies were "no". No reply was cut off.

## Secondary estimates

- **Strict parser:** 0 / 1 for Gemini's held-out image-free replies. Groq's results match its primary estimates.
- **Abstentions using the word "unknown":** 0 / 1 for Gemini and 0 / 40 for Groq, held out.
- **Paired comparison:** unavailable. The only shared replies were one held-out image-free pair, and the minimum is 20.

## Why Gemini stopped

Seven requests produced five server errors, one timeout and one reply. The last five were failures, so the run paused for 30 minutes. The next request also failed, which triggered the stop rule again and ended the run.

The protocol didn't say whether the failure count restarts after a pause. Before the run, the maintainer decided that it doesn't. If it had restarted, Gemini would have continued.

## Interpretation

- Groq's 0% accuracy reflects its reply format. Whether its replies gave an answer later in the text was not examined.
- Gemini's result reflects provider failures, not the model.

## Data

[Analysis](assets/m8/analysis.json). The run used commit `d319b46`. The providers' free-tier limits could not be confirmed beforehand, so the run relied on the rate-limit stop rule. Raw replies are private. See the [general limitations](results.md#limitations).
