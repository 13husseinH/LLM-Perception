# Changelog

## Unreleased

- Add the M8 answer parser `leading-answer-1.0` (`xai_vision.answer_parsing`):
  - It accepts a leading yes, no or unknown after case, width, whitespace, wrapper and answer-label normalization.
  - It counts an explicit statement that no image was supplied, or a request for one, as abstention.
  - It keeps an answer committed before a reply hit the token limit.
  - No run uses it yet. The strict `bounded-token-1.0` parser and existing journals and exports are unchanged.
- Draft the M8 pre-registered protocol in `docs/m8-protocol.md`. It awaits owner approval, and no M8 provider request has been sent.

## 0.3.0rc1 (private candidate)

- Inspect exported museum runs, paired controls, parser outcomes and operational failures in the local comparison dashboard. Download normalized reports and start cancellable offline fixture jobs from a checkout.
- Run the versioned museum benchmark through the installed CLI. Existing M5 journals and portable snapshots retain their original code, schema and parser versions.
- Prefer `XAI_GROQ_API_KEY` for Groq. Existing installations can use `GROQ_API_KEY` when the project variable is unset.
- Declare the MIT license in distribution metadata and include citation information in the source distribution. The Python distributions contain the engine and CLI. The dashboard, example configurations, museum inputs and saved reports are available in the matching checkout.

This candidate is for private evaluation. The approved live validation is recorded in `docs/m7-live-results.md`. The matching checkout contains the verification record in `docs/m7-candidate.md`.
