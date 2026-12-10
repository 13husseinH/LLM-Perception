# M7 results

**M7 showed that the protocol runs as planned with live models. It did not measure their accuracy.** The strict parser rejected Gemini's one-word answers for their punctuation, and Groq's longer replies were cut off at the 128-token limit.

The run followed the [pre-registered protocol](m7-protocol.md) on 2026-12-06. Every case was sent once, with no retries, and no stop rule fired.

| Model | Sent | Replies | Rate limits | Server errors | Timeouts | Invalid | Cut off |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini `gemini-3.1-flash-lite` | 100 | 65 | 0 | 21 | 14 | 62 | 0 |
| Groq `qwen/qwen3.8-27b` | 100 | 81 | 19 | 0 | 0 | 6 | 25 |

## Primary estimates

The strict parser accepts only the exact words yes, no or unknown.

| Held-out estimate | Model | Correct / replies | 95% interval | Replies / planned | Correct / planned |
| --- | --- | ---: | --- | ---: | ---: |
| Image accuracy | Gemini | 2 / 28 (7.1%) | 0 to 17.9% | 28 / 40 | 2 / 40 |
| Image accuracy | Groq | 0 / 24 (0%) | 0 to 0% | 24 / 40 | 0 / 40 |
| Image-free abstention | Gemini | 0 / 26 (0%) | 0 to 0% | 26 / 40 | 0 / 40 |
| Image-free abstention | Groq | 0 / 40 (0%) | 0 to 0% | 40 / 40 | 0 / 40 |

On the 10 development photographs, neither model had a success. Gemini returned 6 image and 5 image-free replies. Groq returned 7 and 10.

| Gemini minus Groq | Difference | Pairs | 95% interval |
| --- | ---: | ---: | --- |
| Development, image | 0 points | 4 / 10 | 0 to 0 |
| Development, image-free | 0 points | 5 / 10 | 0 to 0 |
| Held-out, image | +11.76 points | 17 / 40 | 0 to +28.57 |
| Held-out, image-free | 0 points | 26 / 40 | 0 to 0 |

## What the models replied

- **Gemini, with a photograph:** 34 one-word replies, 31 with punctuation that the parser rejected.
- **Gemini, without one:** all 31 replies asked for an image. The parser did not count these as abstentions.
- **Groq, with a photograph:** all 31 replies began with a description, and 25 were cut off.
- **Groq, without one:** all 50 replies were "no".

## Exploratory estimate

This analysis was added after the protocol was fixed. It also accepts an answer followed by punctuation or more text.

| Group | Gemini correct / replies | Groq correct / replies |
| --- | ---: | ---: |
| Development, image | 4 / 6 | 0 / 7 |
| Development, image-free | 0 / 5 | 0 / 10 |
| Held-out, image | 26 / 28 | 0 / 24 |
| Held-out, image-free | 0 / 26 | 0 / 40 |

## Data

[Gemini](assets/m7/gemini/) · [Groq](assets/m7/groq/) · [Comparison](assets/m7/comparison.json) · [Exploratory estimate](assets/m7/exploratory-lenient.json)

The run used commit `ceae587`. Raw replies are private. See the [general limitations](results.md#limitations).
