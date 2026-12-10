# Reliability metrics (M4)

These metrics add uncertainty intervals and paired comparisons to saved results. This page applies them to the [M3 results](m3-results.md):

```text
uv run --locked python -m xai_vision.cli reliability-report --observations docs/assets/m3/observations.csv
```

The command prints JSON and makes no model requests.

## Results

Only 41 of 120 main requests had a known expected outcome and a reply from both models. That is too selective a set for ranking them.

| Measure | Gemini | Groq |
| --- | ---: | ---: |
| Replies / planned | 119/120 | 61/120 |
| Coverage, 95% interval | 97.5–100% | 45.8–56.7% |
| Correct / answerable replies | 48/48 | 20/20 |
| Abstained / unanswerable replies | 24/36 | 21/21 |
| Success / replies with a known outcome | 72/84 | 41/41 |
| Success / planned with a known outcome | 72/84 | 41/84 |

On the 41 shared requests, Gemini's success rate was 29.3 percentage points lower than Groq's (95% interval: 25.0 to 35.3 points lower). All 12 disagreements were on questions without an image: Gemini answered and Groq abstained.

| Comparison within a model | Gemini pairs | Groq pairs | Result |
| --- | ---: | ---: | --- |
| Original and small control mask | 12/12 | 2/12 | All answers matched |
| Original and large control mask | 12/12 | 2/12 | All answers matched |
| Small evidence mask and its control | 12/12 | 3/12 | Abstained only when the evidence was hidden |
| Large evidence mask and its control | 12/12 | 3/12 | Abstained only when the evidence was hidden |
| First and repeated request | 30/30 | 7/30 | All outcomes matched |

## Definitions (version 2.0)

Each metric reports its numerator, denominator and eligible population.

- **Coverage:** replies of any kind over planned requests.
- **Accuracy and false abstention:** correct answers, and abstentions, over replies to answerable requests.
- **Abstention recall and unsupported answers:** abstentions, and answers, over replies to unanswerable requests.
- **Abstention precision:** abstentions on unanswerable requests over all abstentions with known answerability.
- **Invalid-output rate:** invalid, truncated or empty replies over all replies.
- **Success:** correct answers on answerable requests plus abstentions on unanswerable ones. It is reported over replies, and over planned requests.
- **Consistency:** matching answers over pairs where both requests received an answer.
- **Perturbed accuracy:** correct answers under a control mask, over pairs where both requests received a reply. A second version includes only pairs where the original answer was correct.
- **Evidence contrast:** the abstention rate with the evidence masked minus the rate with its control masked.
- **Repeat agreement:** matching outcomes between a request and its repetition.

Intervals use 2,000 bootstrap draws over source images, with seed 20261204 and percentile 95% bounds. Fewer than two eligible images gives no interval.

## Metrics for other data

`xai_vision.annotated_metrics` provides four more metrics. They have been tested on constructed examples only.

| Function | Measures |
| --- | --- |
| `object_presence` | Precision, recall, F1, false-positive rate and yes rate for reviewed yes/no labels |
| `pointing_accuracy` | How often the highest-scoring pixel falls inside the reviewed area |
| `controlled_delta` | The probability change from masking the evidence, minus the change from masking a control area |
| `brier_score` | Squared error of classifier probabilities against known labels |
