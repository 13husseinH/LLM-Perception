# 0006 — Bounded synthetic multimodal pilot with explicit provider profiles

- Status: Accepted under the user's M2 engineering authorization
- Date: 2026-11-28
- Related milestones: M2
- Supersedes / superseded by: None

## Context

The user authorized free-tier Groq/Gemini experiments on synthetic images, but no paid usage. M2 originally names OpenAI and compatible adapters; M3 names broader providers. A real pilot is mandatory, not replaceable by fixture responses.

## Decision

Use the official optional OpenAI Python SDK for OpenAI Chat Completions and separately declared Groq/Gemini-compatible profiles. Test each over actual loopback HTTP. Groq's currently documented vision model is `qwen/qwen3.8-27b`; the former Llama 4 Scout endpoint is retired. After Groq reached its daily quota, add Google's documented compatible endpoint with `gemini-3.1-flash-lite` and minimal thinking, using the same frozen pilot as an independent run. This uses the user's explicit authorization to reorder provider integration; it does not begin M3's richer controls or broad comparison work. Model identifiers are allowlisted capability profiles, not arbitrary promises of compatibility.

Keep classifier contracts and behavior intact. Add a generative execution strategy with separate scientific outcomes and operational failures, sharing versioned records, atomic storage and the installed CLI. An API/UI experiment endpoint remains M6 work. Do not force unlike classifier and generated-answer semantics into one response shape.

Use 24 scenes: eight each for color, count and left/right spatial relation. Development and held-out layouts each balance answer classes. Gray opaque masks completely hide the upper target panel or cover an equal-size lower non-target panel; both visibly change the same pixel area. Counterfactuals change the constructed answer. Image-free input contains no image part. Lower-panel position/content differs from the target panel: matching area does not remove this confound.

The live pilot selects indices 0, 1, 6, 7 within each task before inference: 12 balanced scenes, 60 conditions. Repeat all five conditions of index 0 in each task once, producing 15 fresh observations. Report primary and repeated populations separately. The full offline run uses 120 primary plus 15 repeated observations. No cached answer counts as a repetition.

Use sequential calls, bounded attempts, response sizes, deadlines and output tokens. Disable SDK retries; only the executor retries eligible HTTP failures. Uncertain transport/timeouts are preserved and not automatically replayed. Free-tier execution requires explicit user confirmation and zero paid budget; provider billing configuration remains the actual boundary against charges. Paid profiles require a supplied conservative per-attempt reservation, provenance and an approved budget. Unknown cost stays unknown.

## Alternatives considered

Multiple provider SDKs would duplicate transport machinery for compatible endpoints. A generic arbitrary endpoint would expand credential and capability risks. Concurrent requests would complicate quotas, reservations and cancellation for a small pilot. Using all scenes live would exceed Groq's documented daily free input-token allowance when images and repeats are counted. Even the reduced Groq pilot hit the daily quota: quota debit is not equivalent to returned response usage. Preserve those failures instead of switching to paid billing or disguising another model's responses as Groq observations.

## Consequences

The pilot establishes an end-to-end synthetic experiment, not real-world accuracy, general reliability, or internal reasoning. No benchmark claims or confidence intervals are inferred from the small repeated subset. Raw responses and artifacts are local; documentation export is explicit and reviewed. Durable resume, richer controls and provider breadth remain later milestones.

OpenAI SDK 2.54.0 is locked as an optional dependency (Apache-2.0); its small transport dependencies are locked in uv.lock. No upstream source was copied. VLMEvalKit's adapter hooks were read for separation-of-concerns context; the sibling remains untouched.

Sources checked during implementation: [Groq vision](https://console.groq.com/docs/vision), [Qwen profile](https://console.groq.com/docs/model/qwen/qwen3.8-27b), [rate limits](https://console.groq.com/docs/rate-limits), [OpenAI compatibility](https://console.groq.com/docs/openai), [deprecations](https://console.groq.com/docs/deprecations), and [official OpenAI SDK](https://github.com/openai/openai-python).

The fallback profile follows [Google's compatibility documentation](https://ai.google.dev/gemini-api/docs/openai), [Gemini 3.1 Flash-Lite capabilities](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite), and [free-tier pricing](https://ai.google.dev/gemini-api/docs/pricing). Minimal thinking is not the same setting as Groq's disabled thinking; neither the pilot nor its export claims a fair model ranking.
