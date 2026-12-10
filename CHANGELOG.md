# Changelog

## Unreleased

- Add the M8 answer parser `leading-answer-1.0` (`xai_vision.answer_parsing`):
  - It accepts a leading yes, no or unknown after case, width, whitespace, wrapper and answer-label normalization.
  - It counts an explicit statement that no image was supplied, or a request for one, as abstention.
  - It keeps an answer committed before a reply hit the token limit.
  - No run uses it yet. The strict `bounded-token-1.0` parser and existing journals and exports are unchanged.
- Add the M8 pre-registered protocol in `docs/m8-protocol.md`. The owner approved it on 2026-12-06 as merged in #27 (`f5683e9`).
- Add `--max-completion-tokens` and `--timeout-seconds` to the `benchmark` command, so the M8 settings (512 tokens, 60 seconds) are reachable. The defaults stay at the M5/M7 values of 128 tokens and 30 seconds, so existing journals resume unchanged.
- Add the M8 supervisor `scripts/supervise_m8.py` and analysis `scripts/analyze_m8.py`:
  - The supervisor checks the live adapter before a run and applies every protocol stop rule, including the operational-failure pause and the 150-minute deadline.
  - The analysis reports `leading-answer-1.0` as primary and `bounded-token-1.0` as secondary, and accepts only journals recorded with the M8 settings.
  - Both were tested offline with the mock provider and synthetic rows only.
- Record the M8 live run in `docs/m8-live-results.md`. Gemini was stopped early by the operational-failure rule, and Groq finished. Neither yields a usable accuracy estimate.
- Draft the M9 pre-registered protocol in `docs/m9-protocol.md`, for owner approval:
  - It tests an answer-first prompt that also says to answer unknown when no image is provided.
  - It keeps the M8 parser, models, token limit, timeout, budget and stop rules. It proposes 15-second request spacing and one pre-registered resume after certain stops.
- Add `--prompt-version answer-first-1.0` to the `benchmark` command. Without it, plans and existing journals are unchanged.
- The owner approved the M9 protocol on 2026-12-08 as merged in #30 (`f378762`).
- Add `--interval-seconds` to the `benchmark` command for live request spacing, between 6 and 60 seconds. The default stays at 6, so existing journals resume unchanged.
- Add the M9 supervisor `scripts/supervise_m9.py` and analysis `scripts/analyze_m9.py`:
  - The supervisor applies every protocol stop rule, the 15-second spacing and the single pre-registered resume. The resume is refused before 24 hours and when the environment differs from the journal's.
  - The analysis adds the leading-choice rate and a first-session sensitivity analysis to the M8 estimates.
  - Both were tested offline only.
- Record the M9 first-session live run in `docs/m9-live-results.md`:
  - **Groq:** every reply began with an answer word, and it abstained on every observed image-free control. Its estimates are low-coverage, because its first session ended at the deadline after 38 attempts.
  - **Gemini:** stopped by the operational-failure rule after 11 attempts.
- Record the final M9 results in `docs/m9-live-results.md`, after the single pre-registered resume. Both providers finished all 100 cases:
  - **Replies:** every reply began with an answer word, and every observed image-free control was answered unknown.
  - **Held-out image accuracy:** 35 / 37 for Gemini and 27 / 34 for Groq.
- Rewrite the README with a clearer introduction, a quickstart that needs no keys or downloads, and a summary of the M0 to M9 results. Its three pictures are TODO placeholders until new ones are made.
- Prepare `SECURITY.md` and `CONTRIBUTING.md` for outside readers, with private vulnerability reporting, supported versions and a short path for a first contribution.
- Clear the M7, M8 and M9 results for publication. Raw model replies and journals stay private.

## 0.3.0rc1 (private candidate)

- Inspect exported museum runs, paired controls, parser outcomes and operational failures in the local comparison dashboard. Download normalized reports and start cancellable offline fixture jobs from a checkout.
- Run the versioned museum benchmark through the installed CLI. Existing M5 journals and portable snapshots retain their original code, schema and parser versions.
- Prefer `XAI_GROQ_API_KEY` for Groq. Existing installations can use `GROQ_API_KEY` when the project variable is unset.
- Declare the MIT license in distribution metadata and include citation information in the source distribution. The Python distributions contain the engine and CLI. The dashboard, example configurations, museum inputs and saved reports are available in the matching checkout.

This candidate is for private evaluation. The approved live validation is recorded in `docs/m7-live-results.md`. The matching checkout contains the verification record in `docs/m7-candidate.md`.
