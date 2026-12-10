# Test a multimodal model

This guide asks a model about simple generated scenes, then changes or removes the evidence.

## Run locally

```text
uv sync --locked --extra multimodal
uv run --locked --extra multimodal python -m xai_vision.cli multimodal --output results/m2-mock
```

Open `results/m2-mock/report.html`. This uses a built-in test model that reads pixels directly. Each run needs a new output folder.

To recalculate the metrics without calling a model:

```text
uv run --locked python -m xai_vision.cli multimodal-report --run results/m2-mock
```

## Scenes

The `synthetic-evidence-1.0` protocol has 24 scenes: eight each on the color of a square, the number of circles, and whether a square is left or right of a circle.

| Condition | Change | Expected answer |
| --- | --- | --- |
| Original | None | Correct answer |
| Relevant removal | A gray rectangle covers the evidence | `unknown` |
| Matched irrelevant | A gray rectangle of the same size covers another area | Original answer |
| Image-free | No image is sent | `unknown` |
| Counterfactual | The color, count or position changes | New answer |

The model must reply with one allowed word. Extra words or punctuation make the reply invalid.

The full run sends 120 requests and repeats 15. The smaller `pilot` selection, used for live runs, sends 60 and repeats 15. For more conditions, see [controlled evidence](controlled-evidence.md).

## External providers

A live run sends the generated images and questions to the provider.

1. Copy `.env.example` to `.env` and add your key:

   | Provider | Variable |
   | --- | --- |
   | Gemini | `XAI_GEMINI_API_KEY`, or `GEMINI_API_KEY` if that is unset |
   | Groq | `XAI_GROQ_API_KEY`, or `GROQ_API_KEY` if that is unset |
   | OpenAI | `OPENAI_API_KEY` |
   | Anthropic | `ANTHROPIC_API_KEY` |

   Variables already set in your shell take precedence over `.env`.

2. Copy `examples/m2-gemini.json` or `examples/m2-groq.json` to `results/live.json`.
3. In the copy, set `allow_external` to `true`. Set `free_tier_confirmed` to `true` only after checking that your account can't be charged. XAI-Vision can't check your billing settings.
4. Preview the run, then start it:

   ```text
   uv run --env-file .env --locked --extra multimodal python -m xai_vision.cli multimodal --config results/live.json --dry-run
   uv run --env-file .env --locked --extra multimodal python -m xai_vision.cli multimodal --config results/live.json
   ```

OpenAI and Anthropic need a spending limit instead: set `max_spend_usd`, `cost_bound_per_attempt_usd` and `pricing_provenance`. Neither has been [tested live](model-support.md). OpenAI plans to retire `gpt-4.1-mini` on [2027-01-14](https://developers.openai.com/api/docs/deprecations).

## Limits and interruptions

Requests run one at a time. The configuration sets their number, spacing, timeout and overall deadline. Rate limits and server errors can be retried within those limits. Timeouts are not retried, because the provider may have processed the request.

Press Ctrl+C to stop. Completed replies are kept, but the run can't be resumed.

Run folders contain raw model replies. Review them before sharing.

[M2 results](m2-results.md)
