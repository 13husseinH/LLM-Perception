# 0005 — Versioned observations and configuration before derived reports

- Status: Accepted
- Date: 2026-11-27
- Related milestones: M1, M5
- Supersedes / superseded by: None

## Context

Interpretation changes with prompts, preprocessing, metrics, and providers. Current results are transient API payloads.

## Decision

Persist versioned manifests, raw observations, normalized outcomes, and resolved configuration. Separate request fingerprints, observation identities, and attempts. Start with JSON/JSONL artifacts; introduce SQLite execution state when durable resume is needed.

## Alternatives considered

Aggregate-only results; model/sample-name caches; pickle exchange files; immediate remote database.

## Rationale

Results must be inspectable and metrics recomputable without paid inference. Explicit identities prevent stale reuse and false independent repetitions.

## Consequences

Schema evolution requires compatibility/migration tests. Preserve originals. Private records need deliberate export/redaction; raw preservation is not permission to publish. Storage grows, but database infrastructure remains bounded to demonstrated needs.
