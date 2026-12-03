# Model configuration support

Support is configuration-specific. HTTP fixtures establish serialization/error behavior; they are not learned-model validation. No arbitrary provider/model combination is accepted.

| Configuration | Implemented | Offline tests | Recorded live evidence |
| --- | --- | --- | --- |
| `mock-left-red` classifier | M1 | Geometry, fixed target, API/CLI/artifacts | Deterministic fixture only |
| ResNet18 `IMAGENET1K_V1`, CPU float32 | M1 | Injected tiny model, preprocessing | [M1 local validation](m1-validation.md) |
| MobileNet V3 Small `IMAGENET1K_V1`, CPU float32 | M1 | Injected tiny model, preprocessing | [M1 local validation](m1-validation.md) |
| `mock-pixels`, `mock-abstain`, `mock-constant` | M2/M3 | Full protocol, pathological outcomes | Fixtures only |
| OpenAI `gpt-4.1-mini` | M2, reused by M3 | Actual loopback HTTP | Not live-tested |
| Groq-compatible `qwen/qwen3.8-27b`, thinking none | M2, reused by M3 | Actual loopback HTTP | [M2 pilot](m2-validation.md), eight primary quota failures; M3 pending |
| Gemini-compatible `gemini-3.1-flash-lite`, thinking minimal | M2, reused by M3 | Actual loopback HTTP | [M2 pilot](m2-validation.md), full primary coverage and one repeated timeout; M3 pending |
| Anthropic `claude-haiku-4-5-20251001`, thinking disabled | M3 native Messages SDK | Actual loopback HTTP, common error/retry/timeout tests, credentials and normalization | Not live-tested; no paid authorization |
| Separately served local VLM | Documented extension path | No server/model profile claimed | Not live-tested |

Client environment: Python 3.12, locked CPU torch/torchvision; optional OpenAI SDK 2.54.0 and Anthropic SDK 0.125.0. New Anthropic dependency and docstring-parser 0.18.0 are MIT licensed, inspected from installed metadata; no upstream source was copied. All cloud profiles send a single 256x256 RGB PNG or no image, with bounded output and sequential requests. Provider-internal transforms remain unknown. See [M3 configuration details](m3-experiments.md).

The required M3 comparison is separate from M2's historical results. A passing mock suite does not satisfy it. Current status and remaining requirements are in [M3 validation](m3-validation.md).
