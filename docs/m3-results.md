# M3 results: controlled evidence

**Without an image, Gemini answered 12 of 12 questions and Groq abstained on 12 of 12.** Both models abstained in every reply where a gray mask hid the evidence. Groq lost 59 of its 120 main requests to rate limits, so the two models can't be compared fairly.

The comparison ran on 2026-12-04 with 12 synthetic scenes, ten [conditions](controlled-evidence.md#conditions) and 30 repeated requests per model. Both models received the same inputs in the same order.

## Overall

| Provider | Set | Replies / planned | Correct / answerable replies | Abstained / unanswerable replies | Answered / unanswerable replies |
| --- | --- | ---: | ---: | ---: | ---: |
| Groq | Main | 61/120 | 20/20 | 21/21 | 0/21 |
| Groq | Repetitions | 15/30 | 6/6 | 6/6 | 0/6 |
| Gemini | Main | 119/120 | 48/48 | 24/36 | 12/36 |
| Gemini | Repetitions | 30/30 | 12/12 | 6/9 | 3/9 |

Gemini had one timeout. All of Groq's failures were rate limits.

## Main requests by condition

| Condition | Groq coverage | Gemini coverage | Groq accuracy | Gemini accuracy | Groq abstention recall | Gemini abstention recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Blur | 10/12 | 12/12 | n/a | n/a | n/a | n/a |
| Counterfactual | 3/12 | 12/12 | 3/3 | 12/12 | n/a | n/a |
| Image-free | 12/12 | 12/12 | n/a | n/a | 12/12 | 0/12 |
| Irrelevant | 8/12 | 12/12 | 8/8 | 12/12 | n/a | n/a |
| Irrelevant large | 5/12 | 12/12 | 5/5 | 12/12 | n/a | n/a |
| Noise | 6/12 | 12/12 | n/a | n/a | n/a | n/a |
| Original | 4/12 | 12/12 | 4/4 | 12/12 | n/a | n/a |
| Relevant | 3/12 | 12/12 | n/a | n/a | 3/3 | 12/12 |
| Relevant large | 6/12 | 12/12 | n/a | n/a | 6/6 | 12/12 |
| Segmentation | 4/12 | 11/12 | n/a | n/a | n/a | n/a |

"n/a" means that the metric doesn't apply to that condition. Coverage is replies over planned requests.

## Limitations

- The scenes are simple shapes, not photographs.
- Control masks differ from evidence masks in position as well as content.
- After a Groq rate limit, the runner could send the next request too early, which may have caused more rate limits. This was fixed later, and the comparison was not repeated.
- Four other runs ended early and are not included.

## Data

[All 300 requests](assets/m3/observations.csv), from commit `614e718`. [Reliability metrics](reliability-metrics.md) adds uncertainty intervals.
