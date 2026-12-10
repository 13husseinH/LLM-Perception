# Museum benchmark

The benchmark has 50 photographs of vessels from the Cleveland Museum of Art. For each one, the model is asked whether the vessel is taller than it is wide, once with the photograph and once without. Without it, the expected answer is "unknown".

Ten photographs are for development and 40 are held out. Each group has equal numbers of tall and wide vessels.

## Run offline

```text
uv run --locked python -m xai_vision.cli benchmark --manifest benchmarks/cma-vessel-v1/manifest.json --database results/demo.sqlite
uv run --locked python -m xai_vision.cli benchmark-export --database results/demo.sqlite --output results/demo-export
```

This uses a test model that always abstains. If a run is interrupted, repeat the first command to continue it.

## Run with a provider

Set up a [provider key](multimodal-experiments.md#external-providers), and check that your account can't be charged. Then:

```text
uv run --env-file .env --locked --extra multimodal python -m xai_vision.cli benchmark --manifest benchmarks/cma-vessel-v1/manifest.json --database results/gemini.sqlite --provider gemini --confirm-free-tier
```

Use `--provider groq` for Groq. This sends the photographs and questions to the provider.

| Option | Default | M9 setting |
| --- | ---: | ---: |
| `--max-completion-tokens` | 128 | 512 |
| `--timeout-seconds` | 30 | 60 |
| `--interval-seconds` | 6 | 15 |
| `--prompt-version` | Original prompt | `answer-first-1.0` |

Each case is sent once and never retried. To resume, use the same database and settings. A new database starts a new run.

## Export and compare

Exports contain the parsed outcomes and metrics, not the raw replies. To compare the two recorded M5 runs:

```text
uv run --locked python -m xai_vision.cli benchmark-compare docs/assets/m5/gemini docs/assets/m5/groq
```

The result is the first run minus the second, on cases where both models replied. Runs with different questions, labels or settings are rejected.

Exports and comparisons use the strict one-word parser. The M8 and M9 results used `leading-answer-1.0`, through `scripts/analyze_m8.py` and `scripts/analyze_m9.py`.

## Provenance and review

The [selection rules](m5-selection.md) were fixed before any photograph was chosen. An AI coding assistant then reviewed the candidates in a fixed order and labeled the first 25 clearly tall and 25 clearly wide vessels. No person has independently checked the labels.

The museum released every photograph under [CC0](https://www.clevelandart.org/open-access-api). The [manifest](../benchmarks/cma-vessel-v1/manifest.json) lists each artwork, source, label and checksum. The [candidate list](../benchmarks/cma-vessel-v1/candidate-order.csv) shows the review order.
