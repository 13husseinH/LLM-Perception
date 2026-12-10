![XAI-Vision: does a vision model use the image?](docs/assets/banner.svg)

XAI-Vision tests whether a vision model's answers depend on the image, by asking the same question with the visual evidence present, changed or missing.

## Key findings

The latest experiment showed two models photographs of museum vessels and asked whether each vessel is taller than it is wide. It then asked again without the photograph.

- **With the photograph,** on 40 held-out cases, Gemini 3.1 Flash-Lite was correct in 35 of 37 replies, and Qwen 3.8 27B in 27 of 34.
- **Without it,** on the same 40 cases, both models said "unknown" every time: 36 of 36 and 40 of 40 replies.
- **Asked to answer first,** the models did so in all 183 replies, across all 50 cases. With the previous prompt, none of Qwen's 31 replies about photographs began with an answer.

[See limitations](docs/results.md#limitations).

## Quickstart

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.13.10 or a later 0.13 release, then:

```text
git clone https://github.com/13husseinH/XAI-Vision.git
cd XAI-Vision
uv sync --locked
```

Run a demo experiment:

```text
uv run --locked python -m xai_vision.cli multimodal --output results/first-run
```

Open `results/first-run/report.html` to see the results. The demo uses a simple built-in test model, so it needs no API key, GPU or download of model weights.

The [guides](docs/README.md) cover real models, the museum benchmark and the dashboard.

## Links

- [Methodology](docs/methodology.md)
- [Full results](docs/results.md)
- [Contributing](docs/CONTRIBUTING.md)

## License

[MIT](LICENSE). The museum photographs are CC0, from the [Cleveland Museum of Art](https://www.clevelandart.org/open-access-api).
