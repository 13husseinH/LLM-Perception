# Results

Each experiment has a number. M1 tested classifiers, M2 to M4 used synthetic scenes, and M5 onward used museum photographs. M0 and M6 were software work only.

| Experiment | Result |
| --- | --- |
| [M9](m9-results.md): answer-first prompt | Held-out accuracy was 35 of 37 for Gemini and 27 of 34 for Groq. Every reply without a photograph was "unknown". |
| [M8](m8-results.md): new parser, longer replies | No usable accuracy estimate. Provider failures stopped Gemini after 8 requests. None of Groq's image replies began with an answer. |
| [M7](m7-results.md): first pre-registered live run | All 200 requests ran as planned. Scores reflected reply format, not visual judgment. |
| [M5](m5-results.md): first museum run | Scores were near zero because most replies broke the one-word format or were cut off. |
| [M4](reliability-metrics.md): reanalysis of M3 | Only 41 requests could be compared across both models. |
| [M3](m3-results.md): ten kinds of evidence change | Without an image, Gemini answered 12 of 12 questions and Groq abstained on 12 of 12. |
| [M2](m2-results.md): synthetic pilot | Gemini got 36 of 36 answerable questions right, but also answered all 12 without an image. Groq abstained on all 22 unanswerable questions it replied to. |
| [M1](classifier-experiments.md#recorded-example): classifier masking | Masks moved the test model's prediction where expected. ResNet18 also responded to masks. |

"Gemini" is `gemini-3.1-flash-lite`. "Groq" is `qwen/qwen3.8-27b`, served by Groq. Prompts, scoring and dates differ between experiments, so their numbers are not directly comparable.

## Limitations

- **Behavior, not reasoning.** The tests show how answers change with the image, not how a model reaches them.
- **Narrow task.** The museum benchmark asks one question about 50 photographs chosen for clear outlines. It doesn't measure general accuracy.
- **Unchecked labels.** An AI coding assistant labeled the photographs in a single pass. No person has independently checked them.
- **Instruction following.** The M9 prompt told the models to answer "unknown" if no image was provided. Those scores partly measure whether they followed that instruction.
- **Missing replies.** Accuracy counts only the replies received. Failed requests were not retried. If every missing held-out image reply in M9 counted as wrong, the scores would be 35 of 40 and 27 of 40.
- **Small samples.** Each museum question was asked once per run. The results don't support ranking the models.
- **M8 and M9 differ in more than the prompt.** Request spacing and dates also changed, so the improvement can't be credited to the prompt alone.

## Data

The repository includes the benchmark inputs, analysis code and published results. Raw museum replies are private. The M3 and M5 metrics and M7's primary estimates can be recomputed from the published files. M7's exploratory table, M8 and M9 need the private replies.
