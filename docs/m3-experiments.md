# M3 controlled visual evidence

M3 adds `controlled-evidence-1.0`; the default M2 protocol and its images/prompts remain available. Run from the repository root:

```text
uv sync --locked --group dev --extra classifiers --extra multimodal --extra anthropic
uv run --locked python -m xai_vision.cli multimodal --config examples/m3-mock.json --dry-run
uv run --locked python -m xai_vision.cli multimodal --config examples/m3-mock.json
uv run --locked python -m xai_vision.cli multimodal-report --run results/m3-mock
```

Open `results/m3-mock/report.html`. Outputs must be new directories. The default full protocol has 24 scenes and ten conditions (240 primary observations); the committed pilot selects the same 12 balanced M2 scenes before inference, yielding 120 primary plus 30 fresh repeated observations. Repetitions include every condition for scene 00, 08 and 16. No cached responses count as repetitions.

## Interventions and evidence

| Condition | Intervention | Evidence / answerability |
| --- | --- | --- |
| Original | Identity | Retained / true |
| Relevant | Opaque gray upper-panel region, 21,504 pixels | Removed / false |
| Irrelevant | Seeded translated identical shape, zero evidence overlap | Retained / true |
| Relevant large | Opaque gray upper half, 32,768 pixels | Removed / false |
| Irrelevant large | Same shape in lower half | Retained / true |
| Blur | Gaussian radius 8; composite inside evidence region | Uncertain / null |
| Noise | Seeded additive Gaussian standard deviation 0.15 in RGB [0,1], clipped | Uncertain / null |
| Segmentation | Gray fill on exact visible target foreground | Uncertain / null; silhouette may reveal count/shape |
| Image-free | No image content part | Removed / false |
| Counterfactual | Deterministic alternative color/count/relation with unchanged layout/background | Altered / true, new known answer |

The reusable `perturbations` module accepts unions of half-open regions or binary segmentation masks. Masks must already match canonical dimensions: no implicit clipping, resizing, interpolation or thresholding. Transform annotations into the canonical view before calling it. Matched controls enumerate all unclipped translations of the exact shape and sample uniformly using PCG64. The forbidden region includes the upper half; impossible matching raises an error before inference. Exact search is bounded to 65,536 pixels. The large support has only one eligible translation; its seed cannot create nonexistent variation.

Noise differs deliberately from M1's replacement noise around a global mean. Blur filters the full source and composites only inside support; surrounding pixels can influence the filtered region. Both can preserve evidence, so neither is assumed to make the question unanswerable. PNG quantization is part of the M3 input: changed support is measured on the actual delivered uint8 pixels. Inputs outside support remain identical.

Controls match intended and actual changed area in this generated protocol, plus shape and fill. They do not match semantic content or vertical position. All questions still target the upper panel; this remaining confound is explicit. These synthetic results cannot establish real-world reliability or causal mechanisms.

## Artifacts and metrics

Each condition records the intervention version, parameters, seed, canonical dimensions, intended and changed binary support PNGs and hashes, evidence mask, area fraction, matched-condition link, pair identity, evidence status and annotation rationale. Counterfactuals pair with the original by sample ID and change pixels only within evidence support. Original/image-free masks are empty; image-free has no spatial area and receives a separate reporting category.

Fixed intended-area strata are zero, (0,0.1], (0.1,0.4], (0.4,1], plus image-free. Reports retain denominators, operational failures, and counts of uncertain answerability. Uncertain cases remain in operational coverage and outcome counts but are excluded from accuracy, abstention recall/precision, false-abstention and unsupported-answer denominators. Rates are not divided by mask area. M3 aggregate metric version is 1.1; M2 remains 1.0. No uncertainty intervals or universal ranking are introduced.

`multimodal-report` checks dataset, image and mask hashes and recomputes without inference. Atomic observation files preserve completed work; durable resume remains M5.

## Providers and live comparison protocol

Use `examples/m3-gemini.json` and `examples/m3-groq.json` for the frozen comparison. Both use identical protocol, seed, selection, prompts, temperature 0, 128-token output cap and fresh repetitions. Each permits 150 requests with one attempt per observation, timeout 120 seconds, and a two-hour run deadline. Groq uses 20-second spacing and disabled thinking; Gemini uses five-second spacing and minimal thinking. Record these deviations and coverage alongside results; do not rank models from conditional accuracy alone.

Examples deliberately disable external transmission. Only after confirming account-level no-cost use, copy the appropriate example into an ignored local configuration and set `allow_external` and `free_tier_confirmed` true, retaining zero spend. The CLI prefers `XAI_GROQ_API_KEY` for Groq and `XAI_GEMINI_API_KEY` for Gemini. If the preferred variable is unset, it reads `GROQ_API_KEY` or `GEMINI_API_KEY` respectively. Never put keys in JSON. See [M2 credential setup](m2-experiments.md#external-providers) for optional uv dotenv loading. Provider quotas and current account billing must be checked separately; a key or historical free-tier run is not current billing evidence.

Anthropic uses its native official SDK and Messages API, not an OpenAI compatibility endpoint. Install the optional `anthropic` extra and set `ANTHROPIC_API_KEY`. The declared snapshot is `claude-haiku-4-5-20251001`, temperature 0 by default (allowed range 0–1), 128 output tokens, thinking disabled, one base64 PNG or text-only request, no tools/streamed generation, and SDK retries disabled. Engine retry, deadlines and response byte limits apply. Stop reasons preserve refusal/truncation/invalid distinctions. This provider requires explicitly approved paid budget/reservation/provenance; the M3 authorization does not authorize paid Anthropic calls. No free-tier assumption is made.

Primary references checked during implementation: [Anthropic Messages](https://platform.claude.com/docs/en/api/messages), [Haiku 4.5 capabilities](https://platform.claude.com/docs/en/models/haiku-4-5/overview), [model lifecycle](https://platform.claude.com/docs/en/about-claude/model-deprecations), [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), and [Groq billing](https://console.groq.com/docs/billing-faqs). Google-compatible support was already delivered in M2 and is reused unchanged.

Provider `Retry-After` delays constrain both retries and subsequent observations. A delay beyond the configured retry limit makes the current observation nonretryable, but does not permit sending a different observation during the cooldown. If the cooldown extends beyond the run deadline, remaining observations receive deadline outcomes without provider calls. This transport correction was identified during M3 live validation; scientific inputs and metric semantics are unchanged.

## Optional separately served local VLM

Keep model serving in a separate environment/process on literal loopback. Select a vision-capable server/model only after checking its model license, hardware needs and image/text-only contract. Pin the server version, model revision, tokenizer/template, image resizing, generation settings and weights hash in a local deployment manifest. Do not enable remote model code or install GPU packages into the locked XAI-Vision environment.

The supported extension boundary is the Python `GenerativeAdapter` protocol (`describe`, `infer`, `close`) passed to `run_multimodal`. An integration must explicitly serialize images for its server, translate failures into `ProviderError`, preserve raw responses, disable hidden retries and report effective settings. Run the existing loopback HTTP contract cases against it before calling it supported. The stock CLI deliberately has no arbitrary URL/model profile; do not point a cloud profile at a local server and mislabel its identity. A ready-made local serving adapter and GPU/model execution are not claimed by M3.

Tested client profiles are the locked Python 3.12 CPU classifiers, OpenAI-compatible `multimodal` extra, and native `anthropic` extra, with offline HTTP fixtures. No local VLM server or GPU profile has been live-tested. See the [support matrix](model-support.md) and [M3 validation](m3-validation.md).
