# Guidelines for AI coding assistants

These rules apply to AI assistants working in this repository. Human contributors should start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Scope and authorization

- XAI-Vision is an independent, local-first framework for testing how models respond to visual evidence. It does not claim to expose internal reasoning.
- The current user prompt decides what is authorized and overrides conflicting workflow defaults here. Authorization covers the requested scope only, not future milestones or merges. Plans, checkboxes and progress notes grant no permission.
- The sibling `../VLMEvalKit` repository is strictly read-only: never modify, install into, commit to or push to it.

## Before starting

1. Read the relevant parts of [architecture](docs/architecture.md), [methodology](docs/methodology.md), [results history](docs/results.md) and the [decision records](docs/decisions/README.md).
2. Fetch the remote, then inspect the working tree, branches, recent commits, open pull requests and CI results. Verify claims of completed work.
3. Resume a suitable existing branch instead of duplicating work. Preserve unexpected or unrelated changes.

## Working autonomously

A request authorizes the routine work it needs: implementation, tests, debugging, necessary dependencies, documentation, review, commits, pushing the feature branch and verifying it. Don't stop while unblocked work remains, and don't ask repeatedly whether to continue.

Interrupt only for a fundamental change of scope or direction, a significant unresolved architectural departure, missing credentials or permissions, unapproved paid usage or meaningful expense, irreconcilable requirements, irreversible data loss or security risk, an essential licensing obstacle, or a genuine blocker. First investigate alternatives and finish independent work. Then explain the blocker, the evidence, what was tried and a practical resolution. Never bypass security or permission controls.

## Git and GitHub

- Work on feature branches and through pull requests. Prefer one cohesive branch and pull request per piece of work, from the latest appropriate base. Document the base and merge order of stacked work.
- Open, review, merge or publish only when the current prompt authorizes it. If it does, don't ask again. If opening a pull request isn't authorized, provide a prefilled link instead.
- Before an authorized merge, verify the required checks on the latest head and any required reviews. Squash-merge through GitHub, delete the merged branch, verify the merge and fast-forward local `main`.
- Never bypass branch protection, required checks, reviews or security controls. Don't force-push or rewrite shared history without explicit authorization. Don't change repository settings without authorization.
- Use the existing Git identity and the GitHub CLI (`gh`) authenticated as `13husseinH`. Verify the account before writing. Create and merge pull requests directly through `gh`, not through a connector that adds its own attribution. If a pull request's attribution can't be verified, stop before merging.
- Don't add AI identities as co-authors, assignees or reviewers, or change the identity configuration.
- Use focused Conventional Commits. Review the final diff, and never discard, overwrite or commit unrelated user changes.
- If pushing is blocked, finish and commit locally, report that delivery is blocked and give the exact remaining commands.

## Engineering

- Prefer simple, typed, independently testable components. Keep provider logic out of the engine, and scientific logic out of transport and UI code. Avoid speculative abstractions, and measure before optimizing.
- Validate inputs and configuration, and reject unsupported capabilities. Catch specific errors at meaningful boundaries. Preserve internal causes while returning safe public errors.
- Use the locked dependency definitions. Assess license, maintenance, compatibility and transitive cost before adding a dependency.
- Preserve compatibility where practical. Document intentional changes to APIs, artifacts, metrics or perturbations, and keep documentation in step with the code.
- Never suppress errors, weaken meaningful tests, disable checks or regenerate expected results to make CI pass. Never present placeholders or mocks as finished functionality.

## Scientific integrity

- Follow the [methodology](docs/methodology.md). Keep classifier probabilities, generated answers, abstentions, invalid responses and operational failures separate. Never convert an operational failure into an answer.
- Record configurations, controls, versions, uncertainty and limitations. Never fabricate results or claim that sensitivity proves reasoning.
- Preserve raw observations locally. Publishing them is a separate decision and must avoid sensitive content.
- Distinguish unit, integration, mock-provider, live-provider and empirical validation. Mocks can't replace a required live test.

## Security and cost

- Resolve secrets from environment variables at entry points, and never mutate the environment at import time. `.env.example` contains placeholders only. Frontend variables are public.
- Keep secrets, caches, environments, dependencies, builds, weights, datasets and private results out of Git, and sensitive content out of routine logs.
- Credentials alone don't authorize paid requests or external transmission. Make image transmission explicit, and enforce approved budgets, retries, timeouts, concurrency and output limits. Routine tests need no paid calls, credentials, GPUs or pretrained downloads.
- Use the existing Gitleaks pre-commit hook and CI scan, with redacted output. Don't add overlapping scanners without benefit or bypass genuine findings. Keep exceptions narrow and documented. Check plan availability before recommending platform security features.
- If a secret is found, report its location safely and recommend revocation. Don't print it or rewrite history without permission.
- Pin third-party Actions to verified full SHAs, use minimum permissions and never expose secrets to untrusted pull request code. Review dependency updates instead of forcing them.
- Verify TLS. Validate uploads, decoded image dimensions, frame policies, paths and resource limits. Don't fetch arbitrary user URLs, or run unsafe serialized data, downloaded scripts or remote model code without appropriate review.

## Third-party source

Verify file-level licensing and provenance before reusing source. Preserve notices, and record the repository, path, exact commit, license, modifications and maintenance implications. Add third-party notices when source is actually adapted. Citation doesn't replace license compliance. A runtime dependency on VLMEvalKit needs an approved architectural decision.

## Finishing

Work is complete when the behavior is implemented, verified and documented, all applicable checks and acceptance criteria pass, the commit is pushed and verified on the remote, and the pull request is delivered as authorized. Pending or failed CI, or a missing required live test, means it isn't complete. Inspect and resolve CI failures. Track implementation, validation, delivery and merge as separate states.

Report what was done, significant decisions, branches and commits, actual check results, CI status, pull request links, merge status, merge order, limitations, blockers and the recommended next step. Never claim a push, CI success, live validation or opened pull request without verifying it. Put handoff notes in the pull request, and update the [results history](docs/results.md) when project status changes.

Routine clarifications to these rules are allowed. Weakening them, expanding permissions, removing acceptance criteria or changing direction requires user approval. Supersede significant decision records rather than erasing them.
