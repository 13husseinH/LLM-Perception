# M4 reliability metrics and offline validation

The two M3 providers returned 180 of 240 primary responses across 12 synthetic images. Only 41 primary requests have a known target and a response from both providers. Groq's rate limits make the observed subset a poor basis for ranking the models.

## Reproduce the report

From the repository root, run the following command with the locked environment.

```text
uv run --locked python -m xai_vision.cli reliability-report --observations docs/assets/m3/observations.csv
```

The command writes JSON to standard output. It reads the published normalized CSV directly. The regression test pins its SHA-256 and independently joins the provider rows. The export has one record per planned request, including failures. Complete condition blocks, unique identities and compatible annotations are required. An entirely absent scene cannot be discovered from a CSV alone. See the [M3 protocol and original validation](m3-validation.md) for model settings, provenance, plan hashes and the historical cooldown issue.

## Primary results

| Measure | Gemini | Groq |
| --- | ---: | ---: |
| Responses / planned | 119/120 | 61/120 |
| Operational failures | 1 timeout | 59 rate limits |
| Correct / observed answerable | 48/48 | 20/20 |
| Abstained / observed unanswerable | 24/36 | 21/21 |
| Substantive answer / observed unanswerable | 12/36 | 0/21 |
| Success / observed with known target | 72/84 | 41/41 |
| Success / planned with known target | 72/84 | 41/84 |
| Coverage, 95% image bootstrap interval | 97.5–100% | 45.8–56.7% |

Each provider has 36 primary requests with uncertain answerability across blur, noise and segmentation. These contribute to coverage. The 12 disagreements on shared known-target requests all came from image-free prompts. Gemini answered each and Groq abstained. The paired success difference (Gemini minus Groq) is −12/41, or −29.3 percentage points, with a 95% image bootstrap interval of −35.3 to −25.0 points. Of 120 candidates, 79 do not qualify. This comparison describes the available pairs. For example, Groq returned all 12 text-only responses but only 3/12 counterfactuals. Resampling cannot recover the missing answers or correct that selection.

| Within-provider comparison | Gemini qualified / candidate | Groq qualified / candidate | Result among qualifying pairs |
| --- | ---: | ---: | --- |
| Original vs small irrelevant control, matching answers | 12/12 | 2/12 | All matched |
| Original vs large irrelevant control, matching answers | 12/12 | 2/12 | All matched |
| Small relevant vs matched control, abstention difference | 12/12 | 3/12 | +1 for each pair |
| Large relevant vs matched control, abstention difference | 12/12 | 3/12 | +1 for each pair |
| Primary vs fresh repetition, same normalized outcome | 30/30 | 7/30 | All matched |

The repeat subset contains three source images. Gemini returned 30/30 repetitions. Groq returned 15/30, with 15 additional rate limits. Only seven of those responses have an eligible primary counterpart. Consistency on two images and agreement on three images give little information about future images.

## Metric definitions (version 2.0)

The M4 command leaves the historical M2/M3 recomputation path available. Each M4 result identifies its metric, version, numerator, denominator, eligible population and value. A zero denominator produces JSON null and a reason. Primary and repeat summaries are separate, with primary rates also reported by condition. Each comparison reports eligible pairs over candidate pairs and mutually exclusive exclusions, checking operational failures first.

- **Coverage** counts any model response over planned requests. Answer, epistemic abstention, refusal, invalid, empty and truncated responses are distinct. Failure codes have their own counts. The CSV does not expose attempt-level uncertain-completion flags.
- **Accuracy and false abstention** count correct substantive answers and epistemic abstentions, respectively, over all observed answerable requests. **Abstention recall and unsupported answers** use all observed unanswerable requests. **Abstention precision** uses all epistemic abstentions with known answerability. Invalid-output rate counts invalid, truncated or empty responses over all responses. A refusal counts as a response and earns no success.
- **Condition-aware success** counts correct answers on answerable requests plus abstentions on unanswerable requests. The scientific denominator is observed requests with known targets. End-to-end success uses all planned requests with known targets. Operational failures contribute only to the latter denominator.
- **Consistency** requires two substantive answers at the same sample and replicate. Perturbed accuracy uses two responses, regardless of original correctness. The conditional version additionally requires a correct original answer. The relevant/control contrast subtracts the control abstention indicator from the relevant abstention indicator for each observed pair at the same area. The provider contrast subtracts condition-aware successes on identical primary requests. Repeat agreement compares each fresh repetition with its own primary, including abstention as a valid outcome.
- **Uncertainty** uses 2,000 percentile-bootstrap draws, PCG64 seed 20261204 and linear 2.5% and 97.5% quantiles. Each draw samples the candidate source-image hashes with replacement and carries their entire numerator and denominator contributions together. The statistic is the ratio of sums, so images retain their original observation multiplicities. Image-free controls share their original image's cluster. Zero-denominator draws are omitted and the report counts retained draws. Fewer than two eligible images yield an unavailable interval. Identical outcomes can produce a zero-width interval on these synthetic images.

For consistency conditioned on a correct original, the denominator additionally requires a substantive control answer. An invalid or refused control response therefore reduces pair coverage. In conditional perturbed accuracy that same response counts as incorrect.

## Metrics requiring other evidence

The published M3 export lacks reviewed binary presence questions, attribution maps and labeled classifier probabilities. The following versioned Python functions in `xai_vision.annotated_metrics` have fixture validation.

| Function | Eligible population and calculation |
| --- | --- |
| `object_presence` | Reviewed yes/no labels and valid binary responses yield TP/FP/TN/FN, precision, recall, F1, false-positive rate and yes rate. Valid-binary coverage uses every planned row. Exclusions count failures first, then unreviewed labels, then ineligible outputs. |
| `pointing_accuracy` | Fraction of nonempty reviewed masks containing the first row-major maximum of a positive score map. Nonpositive maps count as misses. Empty and missing annotations are tallied separately. |
| `controlled_delta` | Relevant signed fixed-target probability drop minus the matched control drop, per original image and tested pair. Both component drops retain the original target, probabilities and flips. |
| `brier_score` | Mean sum of squared probability errors over labeled classifier vectors with one declared ordered class set. Report the number of missing labels. No calibration result is available for either M3 provider. |

The test suite exhausts all 81 confusion matrices with 0–2 examples per cell and checks empty populations, signed effects and conditional selection. Image-ignoring, always-answer, always-abstain and intermittent-failure fixtures exercise the denominators. Replicating every observation 25 times within its image leaves the interval unchanged. For the faithfulness check, zeroing individual regions ranks pixels of a known left- or right-dependent classifier. Changing the ranked pixel to a held-out intensity on a fresh scene produces the predicted signed contrast in both models. This establishes the controlled fixture behavior. Real-model explanation faithfulness remains unevaluated.
