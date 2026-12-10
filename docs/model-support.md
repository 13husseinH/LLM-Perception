# Model support

Support is specific to each configuration below. Other provider and model combinations are rejected. A local HTTP test checks request and error handling, not how a model behaves.

| Configuration | Offline tests | Live evidence |
| --- | --- | --- |
| Gemini `gemini-3.1-flash-lite`, minimal thinking | Local HTTP server | M2, M3, M5, M7, M8 and [M9](m9-results.md) |
| Groq `qwen/qwen3.8-27b`, thinking off | Local HTTP server | M2, M3, M5, M7, M8 and [M9](m9-results.md) |
| OpenAI `gpt-4.1-mini` | Local HTTP server | None |
| Anthropic `claude-haiku-4-5-20251001`, thinking off | Local HTTP server | None |
| ResNet18 `IMAGENET1K_V1`, CPU | Tiny substitute model, preprocessing | [Recorded example](classifier-experiments.md#recorded-example) with the pretrained weights |
| MobileNet V3 Small `IMAGENET1K_V1`, CPU | Tiny substitute model, preprocessing | Run locally with the pretrained weights |
| `mock-left-red`, `mock-pixels`, `mock-abstain`, `mock-constant` | Full pipeline | Not applicable: these are test fixtures |

The [results history](results.md) links to every live experiment, with its coverage and failures.

All provider configurations send one 256 × 256 RGB PNG or no image, one request at a time, with a limit on output length. Any resizing or cropping inside the provider is unknown.

The museum benchmark runs with Gemini, Groq or the fixtures. OpenAI and Anthropic are available for the synthetic experiments only. Anthropic uses its own SDK, and the other providers use the OpenAI SDK. A [separately served local model](controlled-evidence.md#use-a-local-vision-model) can be connected through the Python adapter interface, but no such model has been tested.

## Platforms

The package is tested in CI with CPython 3.12 on Windows and Linux x86-64, using CPU builds of PyTorch. Other Python versions, operating systems and GPUs are untested.
