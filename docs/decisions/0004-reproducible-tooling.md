# 0004 — Locked environments and a small shared quality toolchain

- Status: Accepted
- Date: 2026-11-27
- Related milestones: M0
- Supersedes / superseded by: None

## Context

Python dependencies lack a transitive lock, frontend dependencies are tracked, and project quality checks are absent.

## Decision

Use pyproject.toml and uv.lock; retain npm and package-lock.json. Use Ruff, mypy, pytest/coverage, ESLint, Prettier, Vitest, and pre-commit with Gitleaks. Initial validation targets are CPython 3.12 and Node 22, with compatible patch versions verified in M0.

## Alternatives considered

Requirements-only management; Poetry; overlapping Python formatters; JavaScript package-manager migration.

## Rationale

These tools provide reproducibility and meaningful checks without duplicate authorities or unnecessary migrations. Local/CI settings share authoritative configuration.

## Consequences

M0 verifies commands and platform compatibility. Targets expand only after validation. Use one CI secret-scanning path plus local staged scanning; private-repository platform security features are optional recommendations subject to availability and authorization. No tooling is installed by this documentation decision.
