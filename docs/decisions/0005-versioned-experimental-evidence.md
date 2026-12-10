# 0005: Versioned results

Accepted, 2026-11-27

**Context.** Results depend on prompts, image processing, metrics and providers. Earlier results were not saved.

**Decision.** Save the configuration, raw replies and parsed outcomes before calculating metrics. Give requests, observations and attempts separate identifiers. Use JSON files, and SQLite where runs must be resumable.

**Alternatives.** Save only totals, cache by model and sample name, use pickle files, or use a remote database.

**Consequences.** Metrics can be recalculated without new requests. Format changes need compatibility tests, and the original files are kept. Saving a raw reply doesn't make it suitable to publish.
