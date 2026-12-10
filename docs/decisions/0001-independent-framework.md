# 0001: Independent framework

Accepted, 2026-11-27

**Context.** [VLMEvalKit](https://github.com/open-compass/VLMEvalKit) supports many multimodal benchmarks, but has more dependencies and assumptions than XAI-Vision needs.

**Decision.** Keep XAI-Vision independent. Use VLMEvalKit only as a reference. Adapted source needs a clear reason, a record of its origin and license compliance.

**Alternatives.** Fork VLMEvalKit, depend on it, or copy major parts.

**Consequences.** XAI-Vision maintains its own small set of adapters and runners. A runtime dependency on VLMEvalKit would need a new decision. The MIT license doesn't relicense adapted code, datasets or model weights.
