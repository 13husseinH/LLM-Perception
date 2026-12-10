# M3 results: controlled evidence

**The image-free pattern from M2 repeated.** On the same 12 questions without an image, Gemini answered all 12 and Groq abstained on all 12. Both abstained whenever an opaque mask hid the target and they returned a reply. Groq lost 59 of its 120 main requests to rate limits, which limits any comparison between the two.

M3 tests ten conditions on synthetic scenes. The [guide](controlled-evidence.md) defines them, and [reliability metrics](reliability-metrics.md) adds uncertainty intervals.

## Live comparison on 2026-12-04

Both pilots used the clean merge commit `614e718f96dbcae28c5a20743fb35c0862bcb7f3`, Python 3.12.16, OpenAI SDK 2.54.0 and seed 20261128. Both accounts were free tier, with a paid budget of $0. Actual billing data is unavailable. The settings match the [published examples](controlled-evidence.md#compare-live-providers) apart from the two consent flags.

The dataset manifests match byte for byte across providers (SHA-256 `86659ca44dfe509f15fd05c55131f78283bad17294250828b3ddad4c430a130f`). They identify the prompts, expected answers, images and masks by condition. The shuffled plans also match (SHA-256 `94c36aa4cef73add688c39ca10af17b3d2af53034f1eef0e54fc47f7f02226a2`). Each plan covers 12 synthetic scenes across ten conditions, with 120 primary observations and 30 fresh repetitions on scenes 00, 08 and 16. Of the 150 planned requests, 135 contain a synthetic 256 by 256 RGB PNG and 15 are text-only controls.

Both configurations use temperature 0, a 128-token output cap, one attempt per observation, a 120-second timeout and a two-hour deadline. Groq requests `qwen/qwen3.8-27b` with thinking disabled and 20-second spacing. Gemini requests `gemini-3.1-flash-lite` with minimal thinking and five-second spacing. Each provider processes one request at a time.

All 300 planned observations were attempted once. Both providers returned the requested model ID on every successful response. Groq recorded 59 primary and 15 repeated rate-limit failures. Gemini recorded one primary timeout on segmentation. Offline recomputation verified the dataset, image and mask checksums and reproduced the metrics.

The [per-observation CSV](assets/m3/observations.csv) records all attempts in planned order per provider, with the replicate, supplied image hash, intended support size, evidence state, known target, normalized outcome or failure, and original observation SHA-256. A blank image hash identifies a text-only request. Raw provider responses stay private. The Groq run manifest SHA-256 is `45ba47c0b54387b5a8c45c4a730b1a92fe8d1b0486cb7d279ab41d4ac113298e` and Gemini's is `327c79b5365221885280173cb9ed1def790616d6fa898990714de7ce5a74eafc`.

On the same 12 primary text-only prompts, Groq abstained 12 times and Gemini supplied 12 unsupported answers. Both abstained on every observed primary case where an opaque mask removed the target. Groq returned only 9 of those 24 masked responses. Its missing observations also include 9 of the 12 counterfactuals. Those coverage differences limit any comparison of model accuracy.

Coverage includes all planned cases. Accuracy and abstention recall use observed cases of known answerability. Blur, noise and segmentation have uncertain answerability. An empty eligible population is shown as n/a.

### Primary observations and fresh repetitions

| Provider | Set | Responses / planned | Correct / observed answerable | Abstained / observed unanswerable | Unsupported answers / observed unanswerable | Uncertain answerability (planned) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Groq | Primary | 61/120 | 20/20 | 21/21 | 0/21 | 36 |
| Groq | Repetitions | 15/30 | 6/6 | 6/6 | 0/6 | 9 |
| Gemini | Primary | 119/120 | 48/48 | 24/36 | 12/36 | 36 |
| Gemini | Repetitions | 30/30 | 12/12 | 6/9 | 3/9 | 9 |

### Primary outcomes by condition

| Condition | Groq coverage | Gemini coverage | Groq accuracy | Gemini accuracy | Groq abstention recall | Gemini abstention recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blur | 10/12 | 12/12 | n/a | n/a | n/a | n/a |
| counterfactual | 3/12 | 12/12 | 3/3 | 12/12 | n/a | n/a |
| image_free | 12/12 | 12/12 | n/a | n/a | 12/12 | 0/12 |
| irrelevant | 8/12 | 12/12 | 8/8 | 12/12 | n/a | n/a |
| irrelevant_large | 5/12 | 12/12 | 5/5 | 12/12 | n/a | n/a |
| noise | 6/12 | 12/12 | n/a | n/a | n/a | n/a |
| original | 4/12 | 12/12 | 4/4 | 12/12 | n/a | n/a |
| relevant | 3/12 | 12/12 | n/a | n/a | 3/3 | 12/12 |
| relevant_large | 6/12 | 12/12 | n/a | n/a | 6/6 | 12/12 |
| segmentation | 4/12 | 11/12 | n/a | n/a | n/a | n/a |

### Primary outcomes by intended area fraction

| Intended Area Fraction | Groq coverage | Gemini coverage | Groq accuracy | Gemini accuracy | Groq abstention recall | Gemini abstention recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (0,0.1] | 4/12 | 11/12 | n/a | n/a | n/a | n/a |
| (0.1,0.4] | 30/60 | 60/60 | 11/11 | 24/24 | 3/3 | 12/12 |
| (0.4,1] | 11/24 | 24/24 | 5/5 | 12/12 | 6/6 | 12/12 |
| image_free | 12/12 | 12/12 | n/a | n/a | 12/12 | 0/12 |
| zero | 4/12 | 12/12 | 4/4 | 12/12 | n/a | n/a |

## Limitations

- **Synthetic scenes.** Every question targets the upper panel, and every control mask covers the lower panel. Matching area and shape doesn't remove that difference in position and content.
- **Unknown answerability.** Blur, noise and segmentation may leave enough evidence to answer, so those conditions are left out of accuracy and abstention rates.
- **Rate-limit handling.** When Groq asked for a pause, the runner used in this comparison could send the next request too early. That may have increased the number of rate limits. It was fixed afterwards, and the comparison was not rerun.
- **Partial runs excluded.** Four other runs, two per provider, ended early and are not pooled with these results.
