# 0003 — Local-first execution and optional integrations

- Status: Accepted
- Date: 2026-11-27
- Related milestones: M0–M3, M7
- Supersedes / superseded by: None

## Context

Development resources and API budgets are limited. Provider SDKs and local models impose different compatibility requirements.

## Decision

Default to local CPU development and mock providers in routine tests. Load provider/local-model dependencies optionally. Defer hosted inference, distributed queues, external databases, and embedded large-model serving. Local SQLite is introduced only when durable execution needs it.

## Alternatives considered

Cloud-first service; install every integration by default; immediate distributed workers.

## Rationale

Most execution and scientific-validation machinery can be built without paid calls or GPUs. Optional integrations reduce installation and maintenance costs.

## Consequences

Live evaluation remains an explicit requirement at designated milestones, subject to approved budget. Incompatible models may use isolated serving environments. Public hosting requires a separate security/cost decision.
