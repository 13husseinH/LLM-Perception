![XAI-Vision: does a vision model use the image?](docs/assets/banner.svg)

[![CI](https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-25564a)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-25564a)](pyproject.toml)

XAI-Vision tests whether a vision model's answers depend on the image. It asks a question with the image, then asks again with the evidence masked, altered or removed. A model that relies on the image should change its answer when the evidence changes, and say "unknown" when the evidence is gone.

It includes a Python engine and command line, a benchmark of 50 museum photographs, and a local dashboard for inspecting recorded runs.

## Key findings

The two latest experiments asked whether a vessel in a museum photograph is taller than it is wide. Each question was also sent without the photograph, where the expected answer is "unknown". The prompt, scoring and stopping rules were fixed in writing before each run.

**M9: the models answered most photographs correctly, and said "unknown" without them.** Results on the 40 held-out photographs:

| Model | Correct with the image | 95% interval | "Unknown" without the image |
| --- | ---: | --- | ---: |
| Gemini `gemini-3.1-flash-lite` | 35 of 37 | 86–100% | 36 of 36 |
| Groq `qwen/qwen3.8-27b` | 27 of 34 | 65–92% | 40 of 40 |

Denominators are the replies received. The other requests failed with server errors or rate limits and were not retried. The prompt told the models to answer "unknown" if no image was provided, so the last column also reflects how well they follow instructions. [M9 results](docs/m9-results.md)

**M8: the same task with an earlier prompt gave no usable accuracy estimate.** Repeated server errors and a timeout stopped the Gemini run after 8 of 100 requests. None of Groq's 31 replies about photographs began with an answer, so none could be scored as correct, and it answered "no" to all 50 questions sent without one. [M8 results](docs/m8-results.md)

M9 changed the prompt to ask for the answer first. All 183 replies then began with one. The request spacing and dates also differed, so the M8–M9 comparison is exploratory. [All experiments](docs/results.md)

## Quickstart

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.13.10 or a later 0.13 release. It can install Python 3.12 for you. No API key, GPU or model download is needed.

```text
git clone https://github.com/13husseinH/XAI-Vision.git
cd XAI-Vision
uv sync --locked
uv run --locked python -m xai_vision.cli multimodal --output results/first-run
```

Open `results/first-run/report.html` to see each test scene under every condition. The "model" in this run is a simple pixel reader that demonstrates the pipeline. Its scores say nothing about real models.

To open the dashboard, you also need Node 22.12 or a later Node 22 release. Start the backend:

```text
uv run --locked uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, start the frontend, then open <http://localhost:5173/dashboard>:

```text
cd frontend
npm ci
npm run dev
```

![The dashboard showing a museum photograph beside its image-free control, with the expected answer and recorded outcome for each](docs/assets/dashboard.png)

*The dashboard with a recorded run from M5, an earlier experiment. "Parser-invalid" means the reply broke M5's strict one-word format.*

**Next steps:** [test a classifier](docs/classifier-experiments.md) · [connect a model provider](docs/multimodal-experiments.md#external-providers) · [run the museum benchmark](docs/museum-benchmark.md) · [use the dashboard](docs/dashboard.md)

## How it works

![One photograph and one image-free control receive the same prompt. The expected answers are yes and unknown.](docs/assets/test-design.svg)

*The M9 design, with one photograph from the benchmark.*

1. **Change the evidence.** The museum benchmark removes the whole image. The synthetic scenes also mask, blur or alter the part that matters, and mask an unrelated area of the same size as a control. For image classifiers, XAI-Vision masks one region at a time and measures how the predicted class's probability moves.
2. **Record every outcome.** Answers, abstentions, unreadable replies and failed requests are counted separately. Museum runs are saved as they go, so an interrupted run resumes without resending a request.
3. **Score with fixed rules.** Versioned parsers and metrics can be recomputed from the saved run without calling a model. Every rate is reported with its denominator.

Everything runs locally unless you configure an external provider and explicitly confirm its use. Gemini and Groq have been tested live. The OpenAI and Anthropic adapters have been tested only against a local HTTP server. [Methodology](docs/methodology.md) · [Architecture](docs/architecture.md) · [Model support](docs/model-support.md)

## Limitations

- **Behavior, not reasoning.** The tests show how answers respond to changes in the image. They don't reveal how a model reaches an answer.
- **A narrow task.** The museum benchmark has one question and 50 photographs chosen for clear outlines. The other scenes are synthetic shapes. Neither measures general accuracy.
- **Unverified labels.** The photograph labels come from a single review by an AI coding assistant, with no independent human check.
- **Not a ranking.** In each run, every museum question was asked once, on free-tier accounts with rate limits and outages. The samples are too small to rank the models.

## Project

XAI-Vision is pre-release software (`0.3.0rc1`) for local use. Read [SECURITY.md](SECURITY.md) before exposing it to a network. Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). To cite the project, use [CITATION.cff](CITATION.cff) and name the version or commit.

## License

The code is [MIT licensed](LICENSE). The museum photographs are CC0, from the [Cleveland Museum of Art](https://www.clevelandart.org/open-access-api). Model weights and provider services have their own terms.
