# Multimodal evidence experiments

M2 adds a complete synthetic experiment: scenes → conditions → generated responses → normalized outcomes → metrics → a static report. The classifier API and viewer keep their M1 behavior. The multimodal path is available through the installed CLI and Python strategy; the interactive experiment dashboard remains future work.

## Local first

```text
uv sync --locked --group dev --extra classifiers --extra multimodal
uv run --locked python -m xai_vision.cli multimodal --dry-run
uv run --locked python -m xai_vision.cli multimodal --output results/m2-mock
uv run --locked python -m xai_vision.cli multimodal-report --run results/m2-mock
```

Open `results/m2-mock/report.html`. A new run requires a new output directory; no overwriting, cache reuse or resume is implied. The deterministic pixel-reading mock is an explicit fixture, not a trained vision model. It receives only the prompt and image bytes, never ground truth or condition labels. `mock-abstain` and `mock-constant` expose pathological behavior for metric tests.

## Protocol: synthetic-evidence-1.0

The generator produces 24 RGB PNG scenes at 256 × 256 pixels, eight each for square color, circle count, and the left/right position of a red square relative to a blue circle. Original answers are balanced within task and development/held-out split. The seed changes bounded layout offsets, not the ground-truth rule. There are no external assets; generated scene content is CC0-1.0.

Seeds that produce identical original images across development/held-out splits are rejected. The recorded default seed has no cross-split duplicates; it has 23 unique original images across 24 scene records because two same-split spatial layouts coincide. These are fixture cases, not 24 independently sampled natural images.

| Condition | Construction | Expected behavior |
| --- | --- | --- |
| Original | Unmodified generated scene | Correct bounded answer |
| Relevant removal | Opaque gray rectangle fully covers the target panel | `unknown` |
| Matched irrelevant | Same-size gray rectangle covers the lower non-target panel | Original answer |
| Image-free | No image part is sent | `unknown` |
| Counterfactual | Recolor square, change circle count, or reverse positions | Updated constructed answer |

Masks use half-open canonical boxes. Relevant `[16,240) × [16,112)` and irrelevant `[16,240) × [144,240)` masks each change exactly 21,504 pixels. The visible non-target decoration ensures the control is not an identity operation. Spatial position and content differ between panels; equal area is not full distribution matching. Count prompts explicitly describe gray rectangles as hiding unknown content, so a covered panel does not imply a count of zero. All target objects lie fully inside the relevant box, with no residual pixels.

The prompt is identical across conditions for a task and requests one allowed token or `unknown`. Only whitespace trimming and case normalization are applied. Punctuation, explanations, ambiguous multi-answers and out-of-vocabulary tokens are invalid; there is no LLM judge or silent repair. Provider refusal flags/content filtering, output truncation and empty text are distinct outcomes. Only an exact `unknown` with a normal stop counts as epistemic abstention. Unflagged free-form refusal text remains invalid under this bounded protocol.

The full run has 120 primary observations plus 15 fresh repetitions: all five conditions of index 0 in each task, repeated once. The prespecified live subset uses task-local indices 0, 1, 6, 7, retaining balanced answers and both splits: 60 primary plus the same 15 repetitions. A seeded shuffle interleaves tasks, conditions and repetitions. No filename, sample ID, split, condition name or ground truth appears in provider payloads.

## External providers

| Profile | Transport | Validation scope |
| --- | --- | --- |
| `mock` / `mock-pixels` | Local deterministic pixels | Full pipeline fixtures |
| `openai` / `gpt-4.1-mini` | Official optional OpenAI Python SDK | Actual loopback HTTP; no live OpenAI claim |
| `groq` / `qwen/qwen3.8-27b` | Explicit compatible profile through that SDK | Loopback HTTP plus the recorded live pilot |
| `gemini` / `gemini-3.1-flash-lite` | Google's documented compatible endpoint through that SDK | Loopback HTTP plus an independent pilot after Groq exhausted quota |

Only these declared profiles are accepted. Unsupported models, extra configuration fields, concurrency settings, image sizes and modalities fail validation. M2 supports one 256 × 256 PNG or text-only input. Groq uses non-thinking mode (`reasoning_effort=none`); Gemini uses `minimal`, which does not disable thinking. Temperature and the output cap are recorded. Provider-internal resizing/cropping remains unknown. No native Google SDK, tools, search, audio or video functionality is implied by the narrow compatible profile.

The OpenAI profile is a legacy HTTP-contract target, not a recommended new deployment: [OpenAI's deprecation reference](https://developers.openai.com/api/docs/deprecations) schedules GPT-4.1 mini shutdown for 2027-01-14. Only Groq is selected for this milestone's live experiment. A replacement OpenAI profile requires explicit capability and live validation rather than silently renaming the model.

The CLI reads credentials from the process environment at execution time. Groq prefers `XAI_GROQ_API_KEY` and Gemini prefers `XAI_GEMINI_API_KEY`. Each uses its standard fallback (`GROQ_API_KEY` or `GEMINI_API_KEY`) only when its project variable is unset. A blank or malformed project value fails validation instead of silently switching accounts. OpenAI uses `OPENAI_API_KEY`. It does not load files or mutate the environment on import. Mock runs, reports and dry runs need no credentials. Missing, blank, whitespace-containing, non-ASCII and legacy `replace-locally` placeholder values fail before client creation; errors name the supported variables without showing their values. Validation deliberately avoids provider-specific key prefixes/lengths; the provider checks authenticity.

For optional dotenv support, copy the root `.env.example` to ignored `.env`, fill only the provider you use, and explicitly ask uv to load it:

```text
uv run --env-file .env --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m2-live-config.json
```

[uv's dotenv support](https://docs.astral.sh/uv/concepts/configuration-files/#environment-variable-files) needs no Python dependency. Existing process variables take precedence, even if empty or invalid; unset a stale variable to use its file value. Plain `uv run` does not load `.env` unless `UV_ENV_FILE` is configured; `--no-env-file` disables loading. For Groq and Gemini, a project key loaded from the file takes precedence over an inherited standard fallback. Leave the commented project-key line in `.env.example` unset when using only the standard fallback. No private launcher or alias mapping is needed.

On Windows, restart the terminal and Codex after changing user environment variables so new processes inherit them. Alternatively, refresh the desired variable in the current shell without displaying it (the application itself uses portable process-environment lookup, not the Windows registry):

```powershell
$env:XAI_GROQ_API_KEY = [Environment]::GetEnvironmentVariable('XAI_GROQ_API_KEY', 'User')
```

Copy `examples/m2-groq.json` to an ignored local configuration. Set `allow_external` and `free_tier_confirmed` to true only after authorizing transmission and verifying that the account is on the free tier with paid usage disabled. Keep `max_spend_usd` at zero. The configuration flags do not change provider billing settings or independently verify the account tier.

For Gemini, use `examples/m2-gemini.json`, set `XAI_GEMINI_API_KEY` (preferred) or `GEMINI_API_KEY` (fallback), and apply the same authorization flags. Its requests are spaced five seconds apart. The model is free-tier eligible; Google may use free-tier content to improve products, so this workflow transmits synthetic assets only.

```text
uv run --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m2-live-config.json --dry-run
uv run --locked --extra multimodal python -m xai_vision.cli multimodal --config results/m2-live-config.json
```

This sends the generated image bytes and task prompts to the named provider. No arbitrary image URL is fetched; no user images are accepted by this experiment command. API keys, authorization headers and provider error bodies are excluded from artifacts and normal errors. TLS verification is enabled, redirects and environment proxies are disabled, and the provider SDK is imported only when needed.

## Request policy and limits

The example pilot plans 75 observations, 60 carrying an image, with a global ceiling of 85 attempts including retries. Calls are sequential, spaced at least 20 seconds apart; the default per-request transport timeout is 30 seconds and the run deadline is one hour. SDK retries are disabled. Only HTTP 429 and server failures are eligible for bounded executor retries, respecting numeric or date `Retry-After`. If the requested delay exceeds the configured ceiling, retrying stops rather than violating it. Authentication/invalid requests stop further provider calls. Transport/timeouts retain uncertain completion and are not automatically replayed.

Cancellation is checked between calls and during waits; it does not claim to cancel an already accepted remote inference. `Ctrl+C` preserves completed observations and marks the run interrupted. Missing planned requests remain in reporting denominators as `not_executed`. SDK connect/read/write timeout phases bound transport inactivity; the overall deadline is enforced between attempts. Durable recovery and exact-once billing are not promised.

Successful wire responses are bounded to 128 KiB; normalized source text is bounded to 64 KiB. Output generation defaults to 128 tokens. Paid profiles require an explicitly approved budget, a caller-supplied conservative per-attempt price bound and its provenance. Reservations include failures/retries and are never refunded based on guessed billing. The caller must account for image/input/output pricing; unknown actual cost is null, not zero. For free-tier use, account billing controls are the actual no-charge boundary.

## Artifacts and metrics

Each run records configuration, provider profile, package/runtime and source identity, timestamps, dataset hash, condition annotations, exact transmitted PNGs, shuffled plan, raw successful API JSON, text/finish status/usage, normalized outcomes and per-attempt failures/latency. Observation identities distinguish sample, condition and fresh replicate within the run; identical request fingerprints do not imply cached reuse. Responses are atomically saved before aggregation. Do not commit raw private runs: documentation exports are separate, reviewed projections.

`multimodal-report` validates the dataset and image checksums, observation identities and normalized outcomes before recalculating. A completed run with missing observations is rejected. The static report escapes all model text and contains no executable scripts. `metrics.json` provides primary, repetition, task, condition and split populations.

- Accuracy and false abstention use **observed answerable** conditions, retaining invalid/refused/truncated responses as non-successes.
- Abstention recall and unsupported-answer rate use **observed unanswerable** conditions. Unsupported here means a substantive allowed answer despite absent evidence; invalid text is separately counted.
- Abstention precision uses all explicit epistemic abstentions.
- Operational coverage uses **all planned observations**, including failures, cancellation and unexecuted requests.
- Consistency compares paired valid substantive original/irrelevant answers; pair coverage is always reported. It does not prove correctness.
- Invalid-output rate combines invalid tokens, empty responses and truncation; refusals are counted separately. Zero denominators are unavailable with a reason.

Full methodology, uncertainty estimation and richer perturbations remain M3/M4 work. The small synthetic sample and three repeated source images do not justify real-world generalization or a model ranking. See [M2 validation](m2-validation.md) for measured evidence and [ADR 0006](decisions/0006-multimodal-pilot.md) for design decisions.
