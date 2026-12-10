# Model support

Only these configurations are accepted.

| Model | Tested with the real model | Museum benchmark |
| --- | --- | --- |
| Gemini `gemini-3.1-flash-lite` | Yes | Yes |
| Groq `qwen/qwen3.8-27b` | Yes | Yes |
| OpenAI `gpt-4.1-mini` | No, local HTTP tests only | No |
| Anthropic `claude-haiku-4-5-20251001` | No, local HTTP tests only | No |
| ResNet18 `IMAGENET1K_V1` | Yes, on CPU | Not applicable |
| MobileNet V3 Small `IMAGENET1K_V1` | Yes, on CPU | Not applicable |

Built-in test models (`mock-left-red`, `mock-pixels`, `mock-abstain`, `mock-constant`) check the software. Their scores say nothing about real models.

Multimodal models receive one 256 × 256 PNG or no image. Providers may resize it internally.

CI tests Python 3.12 on Windows and Linux x86-64. Other platforms and GPUs are untested.

To connect another model, implement the `GenerativeAdapter` protocol and pass it to `run_multimodal`.
