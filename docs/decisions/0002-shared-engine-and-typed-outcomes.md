# 0002: Separate classifier and generative results

Accepted, 2026-11-27

**Context.** Classifiers return probabilities and generative models return text. The original service also mixed inference, scoring and display.

**Decision.** Move scoring into a package shared by the command line and API. Use separate record types for classifier results, generated replies and failures.

**Alternatives.** Keep extending the service, use one "confidence" field for all models, or score separately in the web app and command line.

**Consequences.** A failed request can't be mistaken for an answer. Each model type needs its own experiment code. The existing web API is kept through wrappers.
