# M2 validation

Status: implementation validation and the authorized live pilot are in progress. This document will record final evidence before delivery; it does not claim milestone completion or a passing CI run.

## Offline evidence

The expanded full suite passed 78 Python tests with 95.90% combined application branch coverage. This includes actual loopback HTTP serialization of both OpenAI and Groq profiles, payload image decoding, text-only requests, malformed output, refusal/truncation parsing, HTTP 400/401/403/429/500 handling, retry coordination, budgets, deterministic scene geometry, independent metric recomputation, interruption, checksum validation and real HTTP timeouts.

Ruff lint/format, mypy (19 application source files), lock verification and the wheel build passed. The wheel smoke test exercises the installed CLI outside the checkout. Windows Application Control blocked the generated end-of-file hook launcher; the hook now uses the same installed Python module directly, matching the existing YAML-hook approach. No check or security policy was disabled.

The complete pixel-reading fixture run executed 120 primary and 15 fresh repeated observations. Its exact constructed answers and abstentions match all conditions. This demonstrates fixture arithmetic and pipeline behavior, not learned-model quality. An always-abstain fixture has zero answerable accuracy despite perfect abstention recall.

The unchanged frontend passes lint, formatting, seven component tests and production build. Coverage remains 100% statements/lines/functions and 96.42% branches. No new browser dashboard or browser E2E validation is claimed.

## Live pilot

The user authorized free-tier Groq/Gemini use of synthetic images with no paid usage. The selected Groq pilot is 12 balanced scenes, five conditions each, plus 15 fresh repeats (75 observations). Keys were resolved from the Windows user environment at execution, never copied into repository files or output.

The pilot uses `qwen/qwen3.8-27b`, temperature 0, non-thinking mode, 128 output tokens, sequential calls and 20-second spacing. Raw local artifacts are in ignored `results/m2-groq`. Results and the reviewed evidence export will be recorded after the run completes. OpenAI is HTTP-tested only; Gemini is not implemented.

## Limitations

Synthetic geometric tasks and held-out layouts test a narrow protocol. They are not natural-image benchmarks, a calibrated reliability estimate, causal evidence or a window into internal reasoning. The repeated subset is small; no population confidence intervals are claimed. Rate limits, free-tier availability and provider internals can change. Actual provider billing is not exposed by response token counts; unknown cost must remain unknown.
