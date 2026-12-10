# M5 results: first museum run

**The scores were near zero because most replies broke the required format.** The parser accepted only the exact words yes, no or unknown. The results don't measure how well the models judge shape.

Each model was sent 50 photographs and 50 image-free controls from the [museum benchmark](museum-benchmark.md), once each.

| Group | Gemini replies | Gemini successes | Groq replies | Groq successes |
| --- | ---: | ---: | ---: | ---: |
| Development, image | 10/10 | 0/10 | 7/10 | 0/7 |
| Development, image-free | 10/10 | 0/10 | 10/10 | 0/10 |
| Held-out, image | 40/40 | 2/40 | 24/40 | 0/24 |
| Held-out, image-free | 40/40 | 0/40 | 40/40 | 0/40 |

Success means a correct answer with the image, or "unknown" without it. Success counts are over replies.

- **Gemini:** 96 of 100 replies were invalid. Of these, 46 were an allowed word with extra punctuation, and 50 had several words.
- **Groq:** of 31 replies about photographs, 24 were cut off at the 128-token limit and seven were invalid. It answered "no" to all 50 questions without a photograph. The other 19 requests hit rate limits.

## Data

[Gemini](assets/m5/gemini/) · [Groq](assets/m5/groq/) · [How to compare them](museum-benchmark.md#export-and-compare)

Both runs used commit `80c0f83`. Raw replies are private.
