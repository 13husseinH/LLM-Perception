# Agent operating guidelines

## Purpose and scope

XAI-Vision is an independent, local-first framework for reproducible visual-evidence testing and model reliability diagnostics. It does not claim to expose internal reasoning.

The current user prompt determines operation authorization and overrides conflicting repository workflow defaults. A roadmap entry or agent-written progress note does not grant permission. Authorization applies to the requested scope, not future milestones or unconditional future merges. Never begin an unauthorized milestone. The sibling `../VLMEvalKit` repository is strictly read-only: never modify, install into, commit to, or push to it.

## Start and recover context

1. Read this file, [ROADMAP.md](ROADMAP.md), relevant [architecture](docs/architecture.md), [methodology](docs/methodology.md), and accepted [ADRs](docs/decisions/README.md).
2. Inspect working tree, branches, recent commits, remotes, and the active roadmap handoff. Fetch XAI-Vision's remote state.
3. Verify the authorized milestone, actual completed work, dependencies, unmerged changes, and available CI results. A checkbox is not evidence.
4. Resume a suitable existing branch instead of duplicating work. Preserve unexpected or unrelated changes; isolate authorized changes where practical.
5. Use [CONTRIBUTING.md](CONTRIBUTING.md) for commands. Do not run planned commands as though implemented.

## Execute autonomously

“Do M1” authorizes all routine work required for M1: implementation, appropriate tests, debugging, refactoring, necessary dependencies, documentation, checks, review, commits, feature-branch push, remote verification, and prefilled PR links.

Do not stop after planning, one task, or a commit while unblocked work remains. Resolve ordinary failures and rerun affected checks. Make reasonable decisions within approved scope and document significant ones. Do not repeatedly ask whether to continue, test, fix, commit, or push.

Interrupt only for fundamental scope/direction changes, significant unresolved architectural departures, missing credentials/permissions, unapproved paid usage or meaningful expense, irreconcilable requirements, irreversible data loss/security risk, essential licensing obstacles, or a genuine blocker.

Before interrupting, investigate alternatives and complete independent work. Explain the blocked requirement, evidence, attempted alternatives, why user involvement is necessary, and a practical resolution. Never bypass security or permission controls.

## GitHub Flow

- Use feature branches and PRs; respect protected `main`. Determine permission to open, review, merge, publish, or perform other GitHub operations from the current user prompt. Do not treat these guidelines as either a permanent prohibition or blanket authorization. If the current prompt authorizes opening or merging, perform it without asking again.
- Never bypass branch protection, required checks/reviews, or security controls. Do not force-push or rewrite shared history without explicit authorization.
- Use the existing Git identity and authenticated GitHub account. Do not add AI identities as co-authors, assignees, or reviewers or change identity configuration.
- For XAI-Vision PR writes, use the GitHub CLI (`gh`) authenticated as `13husseinH`. Verify the account before writing. Create and merge PRs directly through `gh` to avoid ChatGPT Codex Connector attribution. If the PR's attribution cannot be verified, stop before merging.
- Never discard, overwrite, or commit unrelated user changes.
- Start independent work from the latest appropriate base. Prefer one cohesive descriptive branch/PR per milestone.
- Use focused Conventional Commits. Review the final diff, run applicable checks, push the authorized branch to the verified XAI-Vision remote, and verify its remote commit.
- If PR creation is not authorized, provide a URL-encoded prefilled PR link. If authorized, open or resume the actual PR and report its URL. If merge is authorized, verify all required checks on the latest head and applicable review/merge requirements, merge through GitHub without bypass using squash and merge, delete the merged head branch, verify the merge, and fast-forward local `main`. Never substitute a prefilled link for an authorized actual PR.
- For unmerged dependencies, use safe documented stacking; identify base, dependencies, and merge order. Do not silently bypass prerequisites.
- If pushing is blocked, finish local work and commits, report delivery blocked, and provide exact remaining commands.

## Engineering standards

Prefer simple maintainable implementations, descriptive names, typed public contracts, separation of concerns, and independently testable components. Keep provider logic out of the engine and scientific logic out of transport/UI code.

Validate inputs and configuration, reject unsupported capabilities, and catch specific errors at meaningful boundaries. Never convert operational failures into ordinary answers. Preserve internal causes while returning safe public errors.

Use authoritative locked dependency definitions; assess license, maintenance, compatibility, and transitive cost. Avoid speculative abstractions and infrastructure. Measure before optimizing. Preserve compatibility where practical and document intentional API, artifact, metric, or perturbation changes.

Never suppress errors, weaken meaningful tests, disable checks, or regenerate expected results merely to make CI green. Never present placeholders or mocks as finished real functionality. Keep documentation synchronized with implementation.

## Security and scientific integrity

- Keep secrets in environment variables resolved at entry points; no import-time environment mutation. `.env.example` contains placeholders only. Frontend variables are public.
- Ignore local secrets, caches, environments, dependencies, builds, weights, datasets, and private results; verify they are not already tracked.
- M0 establishes Gitleaks pre-commit scanning and one CI secret-scanning path with redacted output. Do not add overlapping scanners without benefit or bypass genuine findings. Exceptions must be narrow and documented.
- Recommend platform secret scanning/push protection only after checking private-repository plan availability; do not change settings without authorization or assume paid features are available.
- Pin third-party Actions to verified full SHAs, use minimum permissions, and never expose secrets to untrusted PR code. Review dependency updates; do not blindly force upgrades.
- Verify TLS; validate uploads, decoded image dimensions, frame policies, paths, and resource limits. Do not fetch arbitrary user URLs or execute unsafe serialized data, downloaded scripts, or remote model code without appropriate review.
- Keep sensitive content out of routine logs. Make external image transmission explicit. Credentials alone do not authorize paid requests; enforce approved budgets, retries, timeouts, concurrency, and output limits.
- Preserve raw scientific observations locally; publication/export is separate and must avoid sensitive content. If a secret is found, report its location safely and recommend revocation; do not print it or rewrite history without permission.
- Follow [methodology](docs/methodology.md): separate classifier probabilities, generated answers, abstention, invalid responses, and operational failures. Record configurations, controls, versions, uncertainty, and limitations. Never fabricate results or claim sensitivity proves reasoning.

## Third-party reuse

Prefer established solutions when beneficial, but never copy blindly. Verify file-level licensing and provenance before reuse. Preserve notices and modification disclosures; record repository, path, exact commit, license, modifications, and maintenance implications. Create third-party notices when source is actually adapted.

No direct VLMEvalKit runtime dependency without a justified and approved architectural change. Citation does not replace license compliance.

## Definition of done and progress

Use the separate implementation, validation, delivery, and merge states in [ROADMAP.md](ROADMAP.md). Update its concise active handoff at meaningful checkpoints and before stopping; do not maintain a transcript or rely on chat alone.

A task requires implemented behavior, appropriate verification, and accurate documentation. Milestone completion additionally requires all mandatory acceptance criteria, applicable lint/format/type/test/build/integration checks, security/compatibility review, documentation, committed/pushed changes, verified remote state, and PR delivery appropriate to the current authorization (prefilled link or actual PR). Required pending/failed CI or live validation prevents full milestone completion. Merge is tracked separately; when explicitly requested, completion also requires verified protected merge and local synchronization, or a clearly reported blocker.

Distinguish implementation, unit tests, integration tests, mock-provider validation, live-provider validation, and empirical validation. Routine tests require no paid calls, credentials, GPUs, or pretrained downloads. Required live tests cannot be waived by substituting mocks. If blocked, finish independent work and report implementation complete with validation blocked.

Inspect and resolve CI failures; investigate discrepancies between docs and code. Do not duplicate completed work. All guidelines are living documents: routine clarifications are allowed, but weakening rules, expanding permissions, removing acceptance criteria, or changing direction requires user approval. Supersede significant ADRs rather than erasing history.

## Completion report

Report completed work and acceptance status; significant decisions; branches/bases and commits; actual checks/results; verified CI or pending/unavailable status; actual or prefilled PR links as authorized; verified merge/synchronization status when requested; dependencies/merge order; limitations, blockers, and incomplete requirements; and recommended next milestone. Never claim a push, CI success, live validation, or opened PR without verification.
