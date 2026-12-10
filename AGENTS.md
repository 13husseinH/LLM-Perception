# Rules for AI coding assistants

People should start with [CONTRIBUTING](docs/CONTRIBUTING.md).

## Authorization

- The current user prompt decides what is authorized, and overrides conflicting defaults here. It covers the requested scope only, not later work or merges. Plans, checkboxes and notes grant no permission.
- `../VLMEvalKit` is read-only. Never modify it, install into it, commit to it or push to it.
- A request includes its routine work: code, tests, necessary dependencies, documentation, commits, and pushing and verifying the feature branch. Don't stop while unblocked work remains, or ask repeatedly whether to continue.
- Interrupt only for a fundamental change of scope or direction, a significant unresolved architectural departure, missing credentials or permissions, unapproved spending, irreconcilable requirements, irreversible data loss or security risk, an essential licensing obstacle, or a genuine blocker. First try alternatives and finish independent work. Then explain the evidence, what was tried and a practical resolution.
- Never bypass security or permission controls.

## Before starting

- Read the relevant [documentation](docs/README.md), including the methodology and design decisions.
- Fetch the remote. Check the working tree, branches, recent commits, open pull requests and CI. Verify claims of completed work.
- Resume a suitable existing branch. Preserve unexpected or unrelated changes.

## Git and GitHub

- Use feature branches and pull requests, based on the latest appropriate base. Document the base and merge order of stacked work.
- Open, review, merge or publish only when the current prompt authorizes it. If it does, don't ask again. If opening a pull request isn't authorized, provide a prefilled link.
- Before an authorized merge, verify the required checks on the latest head and any required reviews. Squash-merge, delete the branch, verify the merge and fast-forward local `main`.
- Never bypass branch protection, checks or reviews. Don't force-push, rewrite shared history or change repository settings without explicit authorization.
- Use the existing Git identity and `gh`, authenticated as `13husseinH`. Verify the account before writing. Create and merge pull requests directly through `gh`, not a connector that adds its own attribution. If attribution can't be verified, stop before merging.
- Don't add AI identities as co-authors, assignees or reviewers, or change the identity configuration.
- Use focused Conventional Commits. Review the final diff. Never discard, overwrite or commit unrelated user changes.
- If pushing is blocked, commit locally, report it and give the exact remaining commands.

## Code

- Prefer simple, typed, testable components. Keep provider logic out of the engine, and scoring out of the API and frontend. Avoid speculative abstractions, and measure before optimizing.
- Validate inputs and configuration. Reject unsupported capabilities. Catch specific errors, keep their causes and return safe public messages.
- Use the lockfiles. Check a dependency's license, maintenance, compatibility and transitive cost before adding it. Review updates instead of forcing them.
- Preserve compatibility where practical. Document changes to APIs, files, metrics or perturbations.
- Never suppress errors, weaken meaningful tests, disable checks or regenerate expected results to make CI pass. Never present placeholders or mocks as finished work.
- Before reusing source, verify its license and origin. Keep its notices, and record the repository, path, commit, license, changes and maintenance implications. Add third-party notices when source is adapted. Citation doesn't replace license compliance. A runtime dependency on VLMEvalKit needs an approved design decision.

## Research

- Follow the [methodology](docs/methodology.md). Keep probabilities, answers, abstentions, invalid replies and failures separate. Never turn a failure into an answer.
- Record configurations, controls, versions, uncertainty and limitations. Never fabricate results, or claim that sensitivity proves or exposes reasoning.
- Keep raw observations locally. Publishing them is a separate decision and must avoid sensitive content.
- Distinguish unit, integration, mock, live and empirical validation. Mocks can't replace a required live test.

## Security and cost

- Read secrets from environment variables at entry points. Never change the environment at import time. `.env.example` contains placeholders only. Frontend variables are public.
- Keep secrets, caches, environments, dependencies, builds, weights, datasets and private results out of Git. Keep sensitive content out of logs.
- Credentials don't authorize paid requests or sending data. Make image transmission explicit. Enforce approved budgets, retries, timeouts, concurrency and output limits. Routine tests need no paid calls, credentials, GPUs or pretrained downloads.
- Keep the Gitleaks hook and CI scan, with redacted output. Don't add overlapping scanners without benefit or bypass genuine findings. Keep exceptions narrow and documented. Check plan availability before recommending platform security features.
- If you find a secret, report its location safely and recommend revoking it. Don't print it or rewrite history without permission.
- Pin third-party Actions to verified full SHAs, use minimum permissions and never expose secrets to untrusted pull request code.
- Verify TLS. Validate uploads, image dimensions, frames, paths and resource limits. Don't fetch arbitrary user URLs. Don't run unsafe serialized data, downloaded scripts or remote model code without appropriate review.

## Finishing

- Work is complete when it is implemented, verified and documented, all applicable checks and acceptance criteria pass, the pushed commit is verified and the pull request is delivered as authorized. Failed or pending CI, or a missing required live test, means that it isn't complete. Investigate and fix CI failures.
- Report implementation, validation, delivery and merge separately. Include decisions, branches, commits, actual check results, links, merge order, limitations, blockers and the recommended next step. Never claim a push, CI result, live test or pull request without verifying it.
- Put handoff notes in the pull request.
- Routine clarifications to these rules are allowed. Weakening them, expanding permissions, removing acceptance criteria or changing direction needs user approval. Supersede significant design decisions rather than erasing them.
