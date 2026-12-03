# 0007 — Versioned controls and conservative answerability

- Status: Accepted within authorized M3 implementation
- Date: 2026-12-02
- Related milestones: M3
- Supersedes / superseded by: None; extends ADR 0006 without reinterpreting M2

## Context

M2 supplies a complete synthetic experiment but only fixed panel controls. M3 requires richer interventions, explicit evidence status, area strata and provider breadth. Historical inputs and metrics must remain interpretable.

## Decision

Add `controlled-evidence-1.0` alongside the unchanged M2 generation path. Use reusable binary support operations, equal-shape translations without clipping/forbidden overlap, two opaque-removal areas, blur, additive pixel noise, target segmentation and constructed counterfactuals. Preserve exact masks, parameters and post-PNG changed support.

Evidence can be retained, removed, uncertain or deterministically altered. Unknown answerability is null, never false. Blur/noise and target silhouettes may leak answers; retain those responses but exclude them from answerability-dependent denominators. Record exclusions and fixed intended-area strata with aggregate metric version 1.1. Counterfactual changes stay inside the evidence region and carry a new known answer and pair identity.

Use the official optional Anthropic SDK with native Messages payloads, an explicit Haiku 4.5 snapshot, disabled thinking and bounded generation. Share transport failure/retry contracts with existing profiles. Reuse M2 Google compatibility. No native Google SDK, GPU environment or generic URL dispatch is needed.

## Alternatives considered

Changing the M2 protocol would invalidate historical comparisons. Treating blur or segmentation as fully removed evidence would assign unsupported ground truth. Random independent pixels would match area while changing geometry; translated masks preserve shape. A generic hosted endpoint would expand credential and capability boundaries unnecessarily.

## Consequences

The new protocol is broader but remains synthetic. Upper/lower location and semantic-content confounds are documented; equal area is not causal identification. The largest mask has only one valid control position. Exact translation search is intentionally bounded to 256x256 total pixel count. Provider response behavior and hidden preprocessing can differ. No learned-model claim follows from the pixel fixture. Two real configurations must complete the documented M3 validation before merge; historical M2 pilots cannot substitute for that requirement.
