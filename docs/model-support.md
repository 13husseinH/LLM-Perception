# Model configuration support

Support is configuration-specific. HTTP fixtures establish serialization/error behavior; they are not learned-model validation. No arbitrary provider/model combination is accepted.

| Configuration | Implemented | Offline tests | Recorded live evidence |
| --- | --- | --- | --- |
| `mock-left-red` classifier | M1 | Geometry, fixed target, API/CLI/artifacts | Deterministic fixture only |
| ResNet18 `IMAGENET1K_V1`, CPU float32 | M1 | Injected tiny model, preprocessing | [M1 local validation](m1-validation.md) |
| MobileNet V3 Small `IMAGENET1K_V1`, CPU float32 | M1 | Injected tiny model, preprocessing | [M1 local validation](m1-validation.md) |
| `mock-pixels`, `mock-abstain`, `mock-constant` | M2/M3 | Full protocol, pathological outcomes | Fixtures only |
| OpenAI `gpt-4.1-mini` | M2, reused by M3 | Actual loopback HTTP | Not live-tested |
| Groq-compatible `qwen/qwen3.8-27b`, thinking none | M2, reused by M3 | Actual loopback HTTP | [M2 pilot](m2-validation.md), eight primary quota failures. [M3 pilot](m3-validation.md#primary-observations-and-fresh-repetitions) returned 61/120 primary and 15/30 repeat responses |
| Gemini-compatible `gemini-3.1-flash-lite`, thinking minimal | M2, reused by M3 | Actual loopback HTTP | [M2 pilot](m2-validation.md), full primary coverage and one repeated timeout. [M3 pilot](m3-validation.md#primary-observations-and-fresh-repetitions) returned 119/120 primary and 30/30 repeat responses |
| Anthropic `claude-haiku-4-5-20251001`, thinking disabled | M3 native Messages SDK | Actual loopback HTTP, common error/retry/timeout tests, credentials and normalization | Not live-tested; no paid authorization |
| Separately served local VLM | Documented extension path | No server/model profile claimed | Not live-tested |

Client environment: Python 3.12, locked CPU torch/torchvision; optional OpenAI SDK 2.54.0 and Anthropic SDK 0.125.0. New Anthropic dependency and docstring-parser 0.18.0 are MIT licensed, inspected from installed metadata; no upstream source was copied. All cloud profiles send a single 256x256 RGB PNG or no image, with bounded output and sequential requests. Provider-internal transforms remain unknown. See [M3 configuration details](m3-experiments.md).

The [M3 comparison](m3-validation.md) records matched input hashes, provider settings, operational failures and condition-specific outcomes.

M5 tested the same Groq and Gemini configurations on 50 reviewed CC0 museum photographs and 50 image-free controls per provider. Gemini returned 100/100 responses. Groq returned 81/100 with 19 rate limits on original images. [M5 outcomes by condition and split](m5-validation.md)

M7 verified clean CPython 3.12.16 installs of the same candidate wheel and sdist on Windows 11 x86-64 and Ubuntu x86-64, using CPU fixtures and saved reports. It reproduced the historical M5 runs from local journals. The approved M7 protocol then ran fresh on both configurations. Gemini returned 65/100 responses, losing 35 to server errors and timeouts. Groq returned 81/100, with 19 rate limits. [M7 live results](m7-live-results.md) [Platform results, resource measurements and tested hashes](m7-candidate.md#verified-files-and-platform-results)
