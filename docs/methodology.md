# Methodology

XAI-Vision changes the visual evidence and measures how a model's answer changes.

![One photograph and one image-free control receive the same prompt. The expected answers are yes and unknown.](assets/test-design.svg)

*The M9 test, with one photograph from the benchmark.*

## Conditions

| Condition | Change | Expected behavior |
| --- | --- | --- |
| Original | None | Correct answer |
| Evidence removed | The relevant area is covered | "Unknown" |
| Matched control | An unrelated area of the same size is covered | Original answer |
| Counterfactual | The evidence is changed to support another answer | The new answer |
| Image-free | No image is sent | "Unknown" |

The museum benchmark uses only the original and image-free conditions. The synthetic scenes use all five, and can add blur, noise and segmentation masks. Those three may leave enough evidence to answer, so they are excluded from accuracy and abstention rates.

Expected answers come from how a scene was built or from reviewed labels, never from the model being tested. The labels, file names and condition names are not sent to the model.

## Outcomes

Each request has one outcome:

- **Answer:** an allowed answer, right or wrong.
- **Abstention:** the model says that it can't tell, such as "unknown".
- **Refusal:** the provider marks the reply as refused.
- **Invalid, empty or truncated:** a reply that can't be read as an answer.
- **Failure:** no reply, because of a rate limit, timeout or other error.

Failures are never counted as answers or abstentions. Fixed parsers classify the replies. No reply is rescored by hand.

## Metrics

| Metric | Definition |
| --- | --- |
| Coverage | Replies ÷ planned requests |
| Accuracy | Correct answers ÷ replies to answerable questions |
| Abstention recall | Abstentions ÷ replies to unanswerable questions |
| Unsupported-answer rate | Answers ÷ replies to unanswerable questions |
| Consistency | Matching answers ÷ pairs where the original and control both received an answer |

Invalid replies count as unsuccessful. Failures lower coverage but are left out of the other rates. If a denominator is zero, the metric is reported as unavailable.

[Reliability metrics](reliability-metrics.md) gives the full definitions.

## Classifiers

A classifier test fixes the class predicted for the original image. It then masks one region at a time and measures:

```text
change = original probability − probability after masking
```

A positive value means that masking lowered the probability. Negative values are kept. The heatmap averages the changes of all the regions that cover each pixel. It summarizes the masks tested and is not a pixel-level explanation.

## Uncertainty and comparison

The 95% intervals come from a bootstrap that resamples source images, with 2,000 draws. This keeps related requests together.

Two models are compared only on cases where both replied, with the same inputs, labels and scoring. The number of excluded cases is always reported.

## Pre-registration

The rules for choosing the museum photographs were fixed before selection. From M7 on, the prompt, scoring and stop rules were fixed before the first request. Analyses added later are labeled exploratory.

## Limitations

- A changed answer shows sensitivity to the image, not how the model reasons.
- A mask can look unnatural, or leave clues behind.
- Providers can change a model without changing its name.

See also the [limitations of the results](results.md#limitations).

## Related methods

- [Captum occlusion](https://captum.ai/api/occlusion.html): measuring attribution by masking
- [Quantus](https://github.com/understandable-machine-intelligence-lab/quantus/): evaluating explanations
- [POPE](https://arxiv.org/abs/2305.10355): testing object hallucination
- [VizWiz VQA](https://vizwiz.org/tasks-and-datasets/vqa/): visual questions that may be unanswerable
