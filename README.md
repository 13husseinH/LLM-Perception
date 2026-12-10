# XAI-Vision

[![CI](https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/13husseinH/XAI-Vision/actions/workflows/ci.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-63dfc0)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)](pyproject.toml)

> **TODO (image 1 of 3): project banner.** Replaces `docs/assets/banner.svg`.

**Does a vision model use the image, or would it have answered anyway?**

XAI-Vision tests this by changing the evidence. It asks a model about an image, then masks, blurs, alters or removes the part that matters and asks again. A model that relies on the image should change its answer when the evidence changes, and say "unknown" when the evidence is gone.

In our first pilot, Gemini answered all 36 answerable questions correctly. It also answered all 12 questions that came with no image at all. An accuracy score alone would have missed that.

> **TODO (image 2 of 3): one question under each condition** (original, evidence removed, unrelated area masked, no image), with the model's answer under each. Replaces `docs/assets/m2/gemini/conditions.png`.

## What you can do with it

- **Test multimodal models** on controlled scenes or 50 museum photographs, each paired with a no-image control. Gemini and Groq have been run live. OpenAI and Anthropic adapters are tested only against a local HTTP server.
- **Test image classifiers** (ResNet18, MobileNet V3 Small) by masking regions and measuring how the predicted class's probability moves.
- **Keep failures visible.** Wrong answers, abstentions, unreadable replies, rate limits and timeouts are counted separately, and every rate shows its denominator.
- **Stop and resume.** Benchmark runs are journaled in SQLite, so an interrupted run continues without resending a request.
- **Compare runs** in a local dashboard, or export JSON, CSV and HTML.

Everything runs on your machine. Images go to an external provider only if you configure one and confirm it explicitly.

## Quickstart

You need [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.13.10 or a later 0.13 release, and Python 3.12, which uv can install for you. These steps need no API key, GPU or model download.

```text
git clone https://github.com/13husseinH/XAI-Vision.git
cd XAI-Vision
uv sync --locked
uv run --locked python -m xai_vision.cli multimodal --output results/first-run
```

Open `results/first-run/report.html` to see each scene under every condition. The "model" here is a simple pixel reader that shows how the pipeline works, so its scores say nothing about real models. Each run needs a new output folder.

**Compare two recorded model runs** from the museum benchmark:

```text
uv run --locked python -m xai_vision.cli benchmark-compare docs/assets/m5/gemini docs/assets/m5/groq
```

**Open the dashboard.** This also needs Node 22.12 or a later Node 22 release. Start the backend:

```text
uv run --locked uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Then start the frontend in a second terminal and open <http://localhost:5173/dashboard>:

```text
cd frontend
npm ci
npm run dev
```

> **TODO (image 3 of 3): dashboard screenshot**, with a museum photograph beside its no-image control. Takes the place of the M1 heatmap figure, `docs/assets/demo/comparison.png`.

**Go further:**
- [Run a real classifier](docs/m1-experiments.md) (downloads official PyTorch weights)
- [Connect Gemini, Groq or OpenAI](docs/m2-experiments.md#external-providers)
- [Run the museum benchmark](docs/m5-benchmark.md)
- [Tour the dashboard](docs/m6-dashboard.md)

## Results so far

The latest experiment, M9, asked whether a vessel in a museum photograph is taller than it is wide. Each question was also asked without the photograph, where the right answer is "unknown". These are the 40 held-out photographs:

| Model | Correct with the image | 95% interval | Said "unknown" without it |
| --- | ---: | --- | ---: |
| Gemini `gemini-3.1-flash-lite` | 35 of 37 | 86–100% | 36 of 36 |
| Groq `qwen/qwen3.8-27b` | 27 of 34 | 65–92% | 40 of 40 |

Denominators are the replies received. The remaining requests hit server errors or rate limits and were not retried. The sample is too small to rank the two models. [Full M9 results](docs/m9-live-results.md)

### How the project got here

| Milestone | What it added | What it showed |
| --- | --- | --- |
| [M0](docs/m0-validation.md) | Locked tooling, tests and CI | The original classifier app gave the same predictions after modernization. |
| [M1](docs/m1-validation.md) | Classifier engine, CLI and signed region effects | Masking moved the test model only where it was built to look. ResNet18 called an abstract scene a *nematode*: sensitivity is not accuracy. |
| [M2](docs/m2-validation.md) | Multimodal tests on synthetic scenes | Gemini got 36 of 36 answerable questions right, but also answered all 12 with no image. Groq abstained on all 22 unanswerable questions it returned a reply to. |
| [M3](docs/m3-validation.md) | Blur, noise, segmentation and matched control masks | The same pattern: with no image, Gemini answered 12 of 12 and Groq abstained 12 of 12. Groq lost 59 of 120 requests to rate limits. |
| [M4](docs/m4-validation.md) | Reliability metrics with uncertainty intervals | Only 41 M3 requests could be compared across both models, too selective a set for a ranking. |
| [M5](docs/m5-validation.md) | Benchmark of 50 CC0 museum photographs, with resume | Scores were near zero. Most replies broke the strict one-word format or were cut off, and Groq answered "no" to every question without an image. |
| [M6](docs/m6-dashboard.md) | Local comparison dashboard | No new model results. |
| [M7](docs/m7-live-results.md) | Release candidate and a pre-registered live run | All 200 requests ran as planned. Scores still measured reply format, not visual judgment. |
| [M8](docs/m8-live-results.md) | New answer parser and a higher token limit | No usable accuracy estimate. Server errors stopped Gemini early, and none of Groq's image replies began with an answer. |
| [M9](docs/m9-live-results.md) | Prompt that asks for the answer first | All 183 replies began with an answer, giving the first usable accuracy estimates (above). |

From M7 on, the questions, scoring and stopping rules were fixed in writing before each live run.

## What the results don't show

- **Not how a model reasons.** XAI-Vision measures how answers respond to changes in the image, not internal reasoning or causes.
- **Not general accuracy.** The tests are small: synthetic shapes and 50 museum photographs chosen for clear outlines. The photograph labels come from a single review by an AI coding assistant, with no independent human check.
- **Not a leaderboard.** Each model was asked each museum question once per run, on free-tier accounts with rate limits and outages.

[Methodology](docs/methodology.md) covers the definitions and assumptions.

## Project information

- **Status:** pre-release (`0.3.0rc1`). It's a local development tool, not a hardened public service. See [SECURITY.md](SECURITY.md) before exposing it to a network.
- **Contributing:** start with [CONTRIBUTING.md](CONTRIBUTING.md). The [architecture](docs/architecture.md) and [roadmap](ROADMAP.md) give the background.
- **Citing:** use [CITATION.cff](CITATION.cff), and name the version or commit you used.
- **License:** [MIT](LICENSE) for the code. The museum photographs are CC0 from the [Cleveland Museum of Art](https://www.clevelandart.org/open-access-api). Model weights and provider services have their own terms.
