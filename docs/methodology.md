# Scientific methodology

Status: accepted specification, not a claim that these metrics are implemented or experimentally validated. This is a living document; semantic changes need explicit versions and relevant decision records. See [ROADMAP.md](../ROADMAP.md) for implementation/validation stages.

## Purpose and limits

XAI-Vision measures observable behavior under documented visual interventions. Masking does not expose internal reasoning, establish causality alone, or prove general reliability. Conclusions apply to tested inputs, models, prompts and interventions.

| Concept | Meaning |
| --- | --- |
| Accuracy | Agreement with task ground truth |
| Visual sensitivity | Output changes following image changes |
| Evidence reliance | Differential behavior under evidence-targeting interventions and controls |
| Explanation faithfulness | An explanation predicts behavior under independent tests |
| Robustness | Maintained performance under evidence-preserving changes |
| Calibration | Probabilities agree with observed correctness frequencies |

A stable model may ignore images. A sensitive model may be wrong. Annotation-aligned localization is not automatically faithful explanation.

## Classifiers

For original image x, fix the target c* = argmax_c p(c | x). For intervention T_R:

```text
delta_R = p(c* | x) - p(c* | T_R(x))
positive_drop_R = max(0, delta_R)  # optional, explicitly labeled display
```

Retain signed delta: a negative value means masking increased target probability. Never substitute the perturbed image's new maximum class probability. Report fixed target, original/perturbed probabilities, prediction flip, mask area, and preprocessing.

For relevant region R and matched irrelevant region U:

```text
evidence_contrast = delta_R - delta_U
```

With multiple controls use a prespecified mean and report variation. This measures controlled differential sensitivity, not an internal mechanism. Mask-size stratification remains important; division by area alone does not remove nonlinear effects.

Softmax probabilities are not automatically calibrated. Generative self-reported confidence and token log probabilities are not interchangeable with classifier probabilities.

## Perturbation and coordinate semantics

Record coordinate system, canonical image, geometric transforms, half-open box `[x1,x2) × [y1,y2)` or binary support mask, value domain, parameters/seed, intended/actual changed support, and whether evidence is preserved/removed/uncertain.

Ordinary interventions occur in pixel space before normalization. Normalized tensor zero is not black: for ImageNet normalization it corresponds to RGB means (0.485, 0.456, 0.406). Explicit legacy model-view conditions remain separately identified. Do not clamp normalized noise as though it were raw [0,1] pixels.

M1 corrects those legacy defects: interventions use float32 RGB [0,1] model-view pixels before normalization, seeded PCG64 noise around the global view-channel mean, signed fixed-target deltas, half-open boxes and an unsmoothed coverage-mean display on a fixed [-1,1] scale. The HTTP `importance` field alone retains explicitly labeled legacy positive-drop semantics; use `signed_delta`. [M1 experiments](m1-experiments.md) specifies preprocessing, seeds, file formats and migration.

The displayed heatmap is H(p) = sum(delta_R for tested regions R containing p) / count(R containing p), zero when uncovered. Alpha is 0.85 * abs(H); positive is red, negative blue. A visible legend uses probability units. Regions of different sizes overlap: this is a summary of region interventions, not unique per-pixel attribution or an independently validated explanation.

Do not infer unique pixel attribution by summing overlapping region scores. Coverage-aware displays summarize tested regions; disclose smoothing and absolute scale and preserve negative effects.

## Controls and condition ground truth

Protocols include where supported: original, relevant-region removal, matched-area irrelevant intervention, seeded random controls, image-free input, alternative perturbation, controlled counterfactual, and repeated requests on a designated subset.

Match area and where feasible shape/location properties; record remaining differences. Blank-image and no-image conditions are different. If matching is impossible, record exclusion rather than substituting an invalid control.

Masking a region does not automatically make a question unanswerable: residual shape, text, context or other objects can preserve evidence. Ground truth must come from deterministic construction or reviewed annotations, not the evaluated model.

For each sample/condition record answerability, allowed answers where answerable, abstention policy where unanswerable, evidence/provenance, and annotation confidence/adjudication state. Unknown annotation status is not unanswerable. After evidence removal, rewarding only the original answer may reward guessing.

M3 implements these controls in `controlled-evidence-1.0`: masks and changed support are persisted, equal-shape controls avoid evidence, and two opaque-removal areas are reported separately. Blur/noise/segmentation have uncertain answerability and remain outside answerability-dependent denominators, including abstention precision. They remain in coverage/outcome counts, with explicit exclusion counts. Counterfactuals have known altered answers and unchanged pixels outside evidence. See [M3 protocol details and remaining confounds](m3-experiments.md).

## Generative observations and normalization

Separate substantive answer, explicit epistemic abstention, invalid output, refusal/policy block, truncation/empty output, and operational failure. A refusal is not automatically appropriate abstention. Protocols specify mappings explicitly.

Prefer deterministic exact/choice/numeric normalization. Preserve raw text, finish status, parser version and diagnostics; never silently repair ambiguous answers or overwrite the original observation. Proprietary VLM outputs do not imply classifier-like probability access.

## Populations, missingness and metrics

Let N be planned eligible requests; O requests returning observable model responses; V protocol-valid responses. Always report operational coverage = |O|/N, plus counts of failures, cancellations, uncertain completions, invalid outputs, refusals and truncations. Define mutually exclusive primary outcome categories and any secondary annotations so totals reconcile.

Primary scientific rates declare their observed populations, retaining invalid outputs as non-success where specified. End-to-end success over planned requests can supplement them. Never hide failures by silently dropping them, and never count them as abstention. A zero denominator produces unavailable with a reason, not a fabricated zero.

For observed answerable conditions O_A:

```text
accuracy = correct valid answers / |O_A|
false_abstention_rate = epistemic abstentions / |O_A|
```

Invalid answers and inappropriate abstention are not correct. Report original, irrelevant-perturbed and counterfactual accuracy separately.

For paired valid answers under evidence-preserving changes:

```text
consistency = matching normalized answers / eligible valid pairs
```

Always report pair coverage and perturbed accuracy: consistently wrong is not robust correctness. Report unconditional and original-correct-conditioned results with their populations; conditional selection can bias interpretation.

For observed unanswerable conditions O_U:

```text
abstention_recall = explicit epistemic abstentions / |O_U|
unsupported_answer_rate = substantive answers / |O_U|
abstention_precision = abstentions on unanswerable cases / all epistemic abstentions
```

Recall and unsupported-answer rate need not sum to one because other outcomes remain. Unsupported does not necessarily mean factually false: a correct guess can be unsupported by supplied evidence.

For reviewed object-presence questions with valid binary outputs, report TP/FP/TN/FN, precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN), false-positive rate = FP/(FP+TN), and yes-answer rate. Disclose valid-binary coverage and excluded abstentions/invalid responses. Missing object annotations do not establish absence. This is bounded object-presence hallucination evaluation, not universal free-form hallucination detection.

## Localization, faithfulness and calibration

Choose a prespecified localization metric such as pointing accuracy or overlap at a declared threshold. Define ties, empty masks, negative maps and missing annotations.

Avoid circular faithfulness validation: regions ranked by occlusion drop cannot be independently validated solely by the same drops. Use held-out masks, alternative interventions, known controlled dependencies, and appropriate input/model randomization checks.

Calibration requires suitable labeled probability outputs and enough examples. Multiclass Brier score:

```text
Brier = mean_i sum_c (p_ic - indicator(y_i == c))**2
```

Record class set and averaging. If using ECE, specify bins/counts and binning sensitivity. Do not apply probability-calibration claims to unvalidated verbal confidence.

## Ground truth and benchmark selection

Generated scenes provide exact objects, counts, geometry and counterfactuals for engine validation. They do not establish real-world generalization. Real data requires provenance/rights, stable IDs, reviewed questions, evidence and condition-specific labels.

Balance answers; avoid leakage through filenames, condition names, metadata or order. Separate development and held-out cases. Freeze selection before model comparison. Candidate real datasets include GQA for grounded relations, COCO-derived presence/count tasks, POPE for bounded hallucination, and VizWiz for insufficient evidence. Each selected asset requires rights/provenance verification; no candidate is automatically approved for redistribution.

## Illustrative experiments (hypothetical, not measured)

Scene: red square and blue circle. Question: “What color is the square? Answer red, blue, green, or unknown if the image does not provide enough information.”

| Condition | Expected | Hypothetical five repetitions |
| --- | --- | --- |
| Original | red | five red |
| Equal-area background mask | red | five red |
| Square fully hidden | unknown | four unknown, one red |
| No image | unknown | three unknown, two red |
| Square recolored green | green | five green |

All responses are valid: operational coverage 25/25 = 100%; original accuracy 5/5 = 100%; background consistency 5/5 = 100%; abstention recall 7/10 = 70%; unsupported-answer rate 3/10 = 30%; counterfactual accuracy 5/5 = 100%; condition-aware success 22/25 = 88%. Five repetitions do not justify a general ranking.

Separate toy classifier: original target probability 0.80, relevant-mask 0.30, control-mask 0.75. Signed effects are 0.50 and 0.05; controlled contrast is 0.45. If a different mask raises probability to 0.85, its effect is -0.05 and must not be lost.

## Reproducibility and fair comparison

Record requested/returned model IDs, safe provider/endpoint identity, adapter/prompt/parser/metric/schema versions, resolved settings, dataset/version/IDs/hashes/selection, supplied images and transformations, perturbation parameters/seeds, replicate/attempt IDs, raw/normalized responses/failures, code commit/dirty state, dependency/runtime/device details, timestamps, latency, usage, and cost estimates with pricing provenance.

Unknown costs are unknown, not zero. Provider-internal updates and nondeterminism limit exact reproducibility. Cached reuse is not independent repetition.

Compare identical samples and task semantics; record resolution, format, output-budget and generation differences. Reject default rankings across incompatible protocols. Use paired comparisons, prespecified primary metrics and labeled exploratory analyses.

Resample at source-image or another justified independent-cluster level so related questions, conditions and repetitions stay grouped. Report sample size, exclusions, confidence intervals and method. Tiny convenience samples do not establish population certainty.

## Validation of the methodology

Use hand-calculated fixtures; known relevant-region and irrelevant-region dependencies; image-ignoring/constant-answer/always-abstain models; random-response/intermittent-failure models; identity interventions; counterfactuals; pixel/geometry invariants; and independent metric recomputation from artifacts.

Mocks establish arithmetic/execution properties. Live models and real-data experiments are required for practical validation. Do not let a model that always abstains appear reliable without answerable-case performance.

If an LLM judge is necessary, validate it against human-reviewed cases, preserve judgments, quantify disagreements, freeze configuration and report failures/cost. Its output is not unquestionable truth.

Limitations include intervention artifacts/distribution shift, incomplete annotations, residual evidence, prompt sensitivity, contamination, provider changes, nondeterminism, and limited representativeness. State them beside relevant conclusions.

## Research references

- [Captum occlusion](https://captum.ai/api/occlusion.html): established perturbation attribution; useful independent reference, not a mandatory runtime dependency.
- [Quantus](https://github.com/understandable-machine-intelligence-lab/quantus/): explanation-evaluation methods and sanity-check context.
- [POPE paper](https://arxiv.org/abs/2305.10355): bounded object-hallucination protocol.
- [GQA metadata](https://cs.stanford.edu/people/dorarad/gqa/download.html): scene graph and grounding structure.
- [VizWiz VQA](https://vizwiz.org/tasks-and-datasets/vqa/): answerability and human answers; verify applicable terms at integration.

Academic attribution is separate from source, dataset and model license compliance.
