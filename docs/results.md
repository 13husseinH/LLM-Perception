# Project status and results

XAI-Vision is pre-release software (`0.3.0rc1`). The classifier engine, synthetic experiments, museum benchmark and dashboard all work locally. Data collection for the latest experiment, M9, is closed, and no further run is scheduled.

Experiments are numbered by project stage. M0 and M6 added tooling and the dashboard, so they have no results to report. M4 reanalyzed the M3 data.

## Results history

| Stage | Question | Outcome |
| --- | --- | --- |
| [M1](classifier-experiments.md#recorded-example) | Do region masks move a classifier's prediction where expected? | Yes for a test model built to depend on one region. ResNet18 also responded to masks, but labeled the abstract scene "nematode": sensitivity is not accuracy. |
| [M2](m2-results.md) | Do multimodal models abstain when the evidence is removed? | On synthetic scenes, Gemini got 36 of 36 answerable questions right, but also answered all 12 sent without an image. Groq abstained on all 22 unanswerable questions it replied to. |
| [M3](m3-results.md) | Does that hold with more kinds of masking and matched controls? | The image-free pattern repeated: Gemini answered 12 of 12 and Groq abstained on 12 of 12. Groq lost 59 of 120 main requests to rate limits. |
| [M4](reliability-metrics.md) | Can M3 support a comparison between the models? | No. Only 41 requests had a known answer and a reply from both models, too selective a set for a ranking. |
| [M5](m5-results.md) | Can the models judge the shape of vessels in real photographs? | Not answered. Most replies broke the strict one-word format or were cut off, so scores were near zero. |
| [M7](m7-results.md) | Does the full protocol run as registered against live providers? | Yes: all 200 requests were sent once. The scores again measured reply format, not visual judgment. |
| [M8](m8-results.md) | Do a more tolerant parser and a higher token limit fix the scoring? | No usable accuracy estimate. Server errors and a timeout stopped Gemini early, and none of Groq's image replies began with an answer. |
| [M9](m9-results.md) | Does asking for the answer first make replies scorable? | All 183 replies began with an answer. Held-out accuracy was 35 of 37 for Gemini and 27 of 34 for Groq. Every control reply was "unknown". |

The models, prompts, parsers and dates differ between stages, so compare numbers across rows with care. M9 was not powered to rank the two models.

## Pre-registered protocols

The rules for selecting the museum photographs were fixed before any were chosen. From M7 on, each run's prompt, scoring and stopping rules were fixed before its first request.

- [Museum photograph selection](m5-selection.md)
- [M7 protocol](m7-protocol.md)
- [M8 protocol](m8-protocol.md)
- [M9 protocol](m9-protocol.md)

## What is published

The repository contains the benchmark inputs, the analysis code, and normalized observations or summary results for each live experiment. Raw museum replies and run journals are kept private. The published files are enough to recompute the M3 and M5 metrics and M7's primary estimates. Recomputing M7's exploratory table, M8 or M9 requires the private journals.

## Open questions

- The photograph labels need an independent human check.
- The benchmark has one question type, and each case was asked once per run. Repeated requests and more varied questions would be needed for broader claims.
- The OpenAI and Anthropic adapters have not been run against the live services.
