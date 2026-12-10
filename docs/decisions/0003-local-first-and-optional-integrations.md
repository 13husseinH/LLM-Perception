# 0003: Local by default

Accepted, 2026-11-27

**Context.** Computing resources and API budgets are limited, and provider SDKs have different requirements.

**Decision.** Develop on local CPUs and use test models in routine tests. Make provider and model libraries optional. Use SQLite only where runs must be resumable.

**Alternatives.** A cloud service, installing every integration, or distributed workers.

**Consequences.** Most work needs no GPU or paid calls. Live tests are separate and need an approved budget. Public hosting would need its own security and cost review.
