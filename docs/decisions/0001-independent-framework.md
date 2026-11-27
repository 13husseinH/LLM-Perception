# 0001 — Independent framework with selective upstream reuse

- Status: Accepted
- Date: 2026-11-27
- Related milestones: M0 onward
- Supersedes / superseded by: None

## Context

VLMEvalKit offers broad multimodal evaluation support, but its dependency footprint, dataset coupling, import behavior, and execution assumptions exceed XAI-Vision's needs.

## Decision

Keep XAI-Vision independent. Treat VLMEvalKit as a read-only reference. Permit narrowly justified source adaptation with provenance and license compliance. Prefer artifact interoperability over runtime coupling.

## Alternatives considered

Fork VLMEvalKit; depend directly on its package; copy major subsystems.

## Rationale

Controlled visual-evidence testing is the differentiator. Independence keeps scientific semantics, security boundaries, and resource requirements manageable.

## Consequences

We maintain a small adapter/runner layer. Adapted code requires notices and exact upstream tracking. A future runtime integration requires an approved superseding decision, not accidental dependency growth. MIT project licensing does not relicense Apache-2.0 portions; dataset and weight rights are separate.
