# Controlled evidence experiments

The `controlled-evidence-1.0` protocol adds blur, noise, segmentation and larger masks to the [basic experiment](multimodal-experiments.md).

## Run locally

```text
uv sync --locked --extra multimodal
uv run --locked --extra multimodal python -m xai_vision.cli multimodal --config examples/m3-mock.json
```

Open `results/m3-mock/report.html`.

## Conditions

| Condition | Change | Answerable |
| --- | --- | --- |
| Original | None | Yes |
| Relevant | Gray mask over the evidence, 21,504 pixels | No |
| Irrelevant | Same mask, moved away from the evidence | Yes |
| Relevant large | Gray mask over the upper half, 32,768 pixels | No |
| Irrelevant large | Same mask over the lower half | Yes |
| Blur | Gaussian blur over the evidence, radius 8 | Uncertain |
| Noise | Gaussian noise over the evidence, standard deviation 0.15 | Uncertain |
| Segmentation | Gray fill over the exact target shape | Uncertain |
| Image-free | No image is sent | No |
| Counterfactual | The evidence changes to a different known answer | Yes |

Conditions marked "uncertain" are left out of accuracy and abstention rates. They still count toward coverage.

The evidence is always in the upper half of the scene, so control masks differ from evidence masks in position as well as content.

The full protocol has 240 requests. The example uses 12 scenes, for 120 requests and 30 repetitions. Each run saves its masks, settings and seeds.

## Compare live providers

Use `examples/m3-gemini.json` and `examples/m3-groq.json`, following the [provider setup](multimodal-experiments.md#external-providers). Both use the same scenes, questions and output limit. Request spacing and thinking settings differ.

For Anthropic, install the `anthropic` extra and use `examples/m3-anthropic.json`. It needs an approved spending limit.

[M3 results](m3-results.md)
