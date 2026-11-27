# 0002 — Shared engine with distinct classifier and generative contracts

- Status: Accepted
- Date: 2026-11-27
- Related milestones: M1 onward
- Supersedes / superseded by: None

## Context

The current service combines inference, scoring, rendering, and API preparation. Classifiers and generative models expose fundamentally different outputs.

## Decision

Separate the engine from API/frontend. Use distinct classifier and generative observations, normalized answer outcomes, and operational failures. CLI and API call the same engine.

## Alternatives considered

Extend the current service indefinitely; use a universal confidence field; maintain separate web and CLI evaluation implementations.

## Rationale

Shared logic supports reproducibility and testing. Typed outcomes prevent fabricated confidence, failure-as-answer behavior, and duplicated metrics.

## Consequences

M1 requires a controlled refactor with compatibility wrappers. Task-specific strategies remain necessary; common orchestration does not imply identical output semantics.
