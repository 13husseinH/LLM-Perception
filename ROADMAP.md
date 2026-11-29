# XAI-Vision development roadmap

This living roadmap turns the classifier application into reproducible visual-evidence testing. [AGENTS.md](AGENTS.md) owns operating rules; [architecture](docs/architecture.md) owns boundaries; [methodology](docs/methodology.md) owns scientific definitions; [CONTRIBUTING.md](CONTRIBUTING.md) owns commands.

The design is approved. Execution is authorized milestone by milestone. Routine refinements may preserve objectives/acceptance criteria; significant scope changes require documented user approval. The current user prompt determines authorized milestones and GitHub operations; the roadmap does not grant permission.

## Status and progress

Track independent axes:

- **Implementation:** not_started, in_progress, blocked, complete.
- **Validation:** not_started, in_progress, pending, blocked, complete (with actual evidence).
- **Delivery:** not_started, local_commits, push_blocked, remote_verified (with prefilled PR link).
- **Merge:** not_opened, open, merged, closed_unmerged; verified separately through Git/GitHub. Once an actual PR exists, its linked live state may be authoritative instead of recording an anticipated merge in the commit being merged.

Full milestone completion requires implementation and mandatory validation complete plus verified delivery. Merge is a separate state. When the current prompt requests it, completion includes a verified protected merge and local synchronization; otherwise feature-branch completion does not imply merge authorization. Pending required CI or required live evidence prevents validation complete. If CI is absent, explicitly report that and the applicable local checks; do not invent a passing run.

| Milestone | Implementation | Validation | Delivery | Merge | Branch / dependency |
| --- | --- | --- | --- | --- | --- |
| M0 | complete | complete | remote_verified | merged | chore/m0-project-foundation; approved Pre-M0 docs |
| M1 | complete | complete | remote_verified | merged ([#8](https://github.com/13husseinH/XAI-Vision/pull/8)) | feat/m1-evaluation-core; M0 |
| M2 | complete | complete ([CI evidence](https://github.com/13husseinH/XAI-Vision/actions/runs/46223339218)) | remote_verified | [#11 live merge state](https://github.com/13husseinH/XAI-Vision/pull/11) | feat/m2-multimodal-evidence; merged M1 |
| M3 | not_started | not_started | not_started | not_opened | feat/m3-controlled-perturbations; M2 |
| M4 | not_started | not_started | not_started | not_opened | feat/m4-reliability-metrics; M3 |
| M5 | not_started | not_started | not_started | not_opened | feat/m5-reproducible-benchmarks; M4 |
| M6 | not_started | not_started | not_started | not_opened | feat/m6-comparison-dashboard; M5 |
| M7 | not_started | not_started | not_started | not_opened | release/m7-public-release; M6 |

Maintain milestone checkboxes and one concise active handoff, not a work transcript. A checkbox is not proof: verify code, commits and checks. Keep completed summaries with implementation/validation evidence and delivery references. Do not require a commit to contain its own hash; Git is authoritative for current head/remote state.

### Active handoff

- Authorized work: simplify Gemini credential configuration, document supported names, remove the obsolete private launcher/guidance, test, push, open a PR and merge after CI passes. M3 remains not_started; no live provider calls or paid usage.
- Base/dependencies: `fix/gemini-project-credentials` from fetched `main` / `origin/main` at `fcb5eda` (merged PR #12); no unmerged dependencies.
- Implementation: complete. Gemini selects `XAI_GEMINI_API_KEY` first and uses `GEMINI_API_KEY` only when the preferred variable is unset. Blank/malformed preferred values fail before client creation. Resolution stays at the CLI entry point; no registry lookup, import-time mutation, new dependency or private mapping. Supported names and dotenv/Windows inheritance behavior documented. Obsolete local launcher and its global guidance removed while preserving unrelated content.
- Validation: complete locally: final full offline suite passed (131 tests, 96.52% branch-inclusive coverage), including both supported variables through actual uv dotenv loading. Ruff, formatting, mypy, lock check, build, installed-wheel offline checks and all hooks passed. A writable temporary pytest cache resolved a local cache permission/teardown issue; final run exited cleanly without warnings. Latest-head cross-platform CI is tracked by PR #13 and must pass before merge. No live/empirical validation required or claimed.
- Security/compatibility: public variable names only; no credential values added to source, logs or artifacts. Standard fallback remains supported; configured invalid preferred values cannot silently switch accounts. Other providers retain their standard variables. No change to authorization, budgets, dependencies, repository visibility or security settings.
- Delivery: implementation commit `1d6dcf6` pushed and remote-verified; [PR #13](https://github.com/13husseinH/XAI-Vision/pull/13) opened. The PR is authoritative for latest-head CI and merge state, including this validation handoff update. Merge/synchronization: merge normally only after all four CI jobs and applicable requirements pass, then fast-forward local main. GitHub reports main is unprotected and private rules require a plan upgrade; no settings or plan changes made. Next recommended milestone is M3, requiring separate authorization.
For later checkpoints record: authorized milestone; four status axes; branch/base; unmerged dependencies; last implementation commit; completed criteria; remaining tasks; checks/results and CI evidence; blockers/alternatives; next executable step; approved deviations. Small debt belongs near its milestone; use issues only for longer-lived work that benefits from them.

## Shared delivery requirements

Every milestone includes applicable checks, synchronized docs, security/compatibility review, final diff review, meaningful commits, verified feature-branch push, and PR delivery appropriate to current authorization (prefilled link or actual PR, including merge when requested). Prefer one cohesive PR using the branch in the status table. Document stacked bases and merge order if prerequisites are unmerged. Never begin an unauthorized milestone.

Routine tests require no paid APIs, secrets, GPUs or pretrained downloads. Mandatory live validation may be blocked by budget/credentials: complete independent implementation, report validation blocked, and never substitute mocks as evidence of live correctness. Do not waive acceptance silently.

## M0 — Foundation and explicit scientific baseline

**Objective/scope:** verify the existing runtime and establish practical tooling without a full restructure. Dependency: approved Pre-M0 documents. Expected components: current backend/models/modules/frontend, root tooling, .github and docs.

Tasks:

- [x] Read and reconcile these approved documents; retain them as the source of guidance rather than recreate competing plans.
- [x] Verify CPython 3.12 and Node 22 patch targets and isolate the development environment.
- [x] Install current dependencies, record versions, start backend/frontend, exercise `/models` and `/analyze` with valid/invalid images.
- [x] Smoke-test both existing pretrained classifier models locally, recording weight identifiers and actual results. Keep downloads out of routine tests.
- [x] Characterize structural/API behavior before modernization; avoid exact cross-hardware score promises.
- [x] Configure pyproject.toml, uv.lock, development group and CPU install policy using the existing package layout. Remove competing manual requirements; any export is generated/labeled.
- [x] Configure Ruff, mypy, pytest/coverage, ESLint, Prettier, Vitest and React Testing Library; implement/verify CONTRIBUTING commands.
- [x] Test fixed-target scoring, mask geometry/immutability, API contracts and frontend loading/success/failure with lightweight injected models.
- [x] Fix bounded input/resource/error defects and blocking synchronous work in the async route without expanding scientific scope.
- [x] Remove tracked node_modules from the index without unnecessary local deletion; add precise ignores, editorconfig and gitattributes. Verify ignored artifacts are not tracked.
- [x] Add pre-commit/Gitleaks, one redacted CI secret scan, locked quality workflows with verified SHA pins/minimum permissions/caching/concurrency, and Dependabot.
- [x] Review dependency advisories with a practical nonduplicated approach. Assess optional GitHub security features against current visibility/plan; do not change settings or incur fees.
- [x] Add a small PR template and SECURITY.md using a verified private reporting route or instructions to request one.
- [x] Correct README claims, distinguish implemented/planned features, and add badges only for actual workflows.
- [x] Record noise-domain, signed-score, coordinate and heatmap debt for M1; do not freeze known scientific defects as correctness expectations.

**Acceptance:** clean install paths documented for Windows/Linux; Linux checks and scoped Windows smoke validation; actual existing application and both local classifiers exercised; route contracts preserved except documented validation corrections; no pretrained downloads in tests; applicable checks pass; coverage measured with justified initial threshold/no hidden exclusions; generated dependencies/secrets/weights untracked; known limitations explicit.

**Tests:** scorer class-switch cases, nondivisible grid geometry, input immutability, upload/model/numeric errors, service injection, frontend states, production build, secret scanning. Runtime baseline includes real local inference, not only imports.

**Deliverables:** verified baseline, reliable tooling/CI, hygiene and updated documentation. **Non-goals:** src migration, provider integration, scientific redesign, Docker or dashboard expansion. **Blockers:** install permissions/network/weights. If required runtime evidence is unavailable, validation remains blocked; independent foundation work continues.

## M1 — Correct classifier engine and reproducible local experiment

**Objective/scope:** shared engine and corrected classifier interventions. Dependency: M0. Components: src/xai_vision contracts/config/engine/CLI, classifier/mock adapters, imaging/metrics/storage, compatibility API wrappers and tests.

- [x] Introduce installable src package and versioned sample/condition/model/response/run/metric contracts.
- [x] Add lazy capability-based registry, classifier/mock adapters and actionable optional-dependency failures.
- [x] Extract service logic into engine; retain compatible routes/entry points.
- [x] Define canonical/model-view policies and transforms. Separate geometry/fill, correct noise/clipping, use half-open boxes and explicit random generators.
- [x] Preserve signed fixed-target deltas; label legacy positive-only outputs. Record preprocessing, exact weights, target, seed, device/dtype and parameters.
- [x] Avoid duplicate original inference; batch only with bounded resources and equivalence checks.
- [x] Replace misleading heatmap aggregation with coverage-aware documented rendering, visible scale, negative effects and region tables.
- [x] Add minimal generated dataset manifests and atomic versioned JSON/JSONL/image artifacts preserving raw outputs needed for metrics.
- [x] Add `xai-vision run --config ...` and an example classifier experiment.
- [x] Test installed package behavior independently of repository-root imports; run real local classifier smoke validation after migration.

**Acceptance:** CLI/API scientific equivalence; seeded fixture reproduction; unaffected pixels unchanged; signed/class-switch cases correct; unsupported settings rejected before inference; historical artifacts versioned; current UI usable; real local smoke passes.

**Tests:** tiny known-dependency models, geometry/transform/dtype/device cases, signed deltas, schema failures, serialization, package installation, CLI/API integration and semantic artifact regression.

**Deliverables:** reusable engine/CLI, corrected classifier visualization, example artifacts. **Non-goals:** remote APIs, durable multiprocess execution, dataset catalog. **Blockers:** accelerator compatibility uses CPU fallback; unavailable weights block live validation only. **Debt resolved:** M0's documented scientific masking/scoring/display limitations.

## M2 — First multimodal evidence experiment

**Objective/scope:** end-to-end controlled multimodal experiment. Dependency: M1. Components: generative contracts, mock/OpenAI/compatible adapters, task protocols, generated scenes, initial metrics/reporting and request policy.

- [x] Implement raw generative/normalized outcome contracts, explicit abstention, refusal/truncation/invalid/failure distinctions.
- [x] Add deterministic mock, official OpenAI and explicit compatible-endpoint adapters with capability validation.
- [x] Add versioned bounded-answer prompts and original/relevant/matched-irrelevant/image-free/simple-counterfactual conditions.
- [x] Generate approximately 24 balanced scenes for color/count/spatial tasks with exact annotations and held-out cases.
- [x] Add basic accuracy, consistency, abstention, unsupported-answer, invalid-output and operational-coverage metrics.
- [x] Preserve raw responses, effective settings, replicate/attempt identities, usage and safe metadata.
- [x] Implement dry-run request counts, approved-spend limits, bounded coordinated retries/timeouts, bounded concurrency and cancellation between calls.
- [x] Test real HTTP serialization through a local fake endpoint, not only method mocks.
- [x] Produce an inspectable static report and document external image transmission.
- [x] Run an approved real VLM pilot with repeated subset; preserve actual artifacts and discrepancies from fixtures.

**Acceptance:** one command executes scenes→conditions→responses→metrics→report; no external calls by default; failures/invalids never count as abstention; authentication/invalid inputs not blindly retried; repetitions not faked through cache; a real generative model completes the pilot for full validation.

**Tests:** payloads/images/text-only requests, response parsing, malformed/truncated/refused output, 429/5xx/timeout, retry/budget bounds, cancellation, hand calculations, mock HTTP integration.

**Deliverables:** multimodal vertical slice, synthetic benchmark, report and real-pilot artifact (or explicit validation blocker). **Non-goals:** general chat, broad providers, LLM judging, public hosting. **Blockers:** paid authorization/credentials; complete mock/implementation work but mark live validation blocked.

## M3 — Controlled perturbations and provider breadth

**Objective/scope:** strengthen controls before broad comparisons. Dependency: M2; unresolved required M2 live validation must be reported and not silently bypassed. Components: perturbation library, annotation policies, Anthropic/Google adapters and support matrix.

- [ ] Add segmentation/region masks, matched-area seeded controls, blur and documented pixel-noise alternatives.
- [ ] Record geometry, actual changed support and retained/removed/uncertain evidence; validate condition answerability.
- [ ] Reject impossible control matching explicitly; add area-stratified reporting and controlled counterfactual pairs.
- [ ] Add Anthropic support using the common contract suite and record effective image/generation settings; Google-compatible support moved to M2 under explicit user authorization, with native Google integration only if a concrete capability requires it.
- [ ] Document optional separately served local VLM path and tested dependency profiles; no mandatory GPU environment.
- [ ] Maintain implemented/mock-tested/live-tested model configuration matrix.
- [ ] Validate at least two real generative configurations across available adapters on a compatible protocol.

**Acceptance:** support/clipping/geometry/reproducibility invariants hold; controls meet area/overlap rules; adapter additions do not alter scientific engine logic; unsupported parameters fail; two-model comparison records deviations and actual evidence.

**Tests:** tiny/odd images, overlaps/transforms, deterministic noise, impossible matching, common adapter contracts, SDK fixtures, real comparison protocol.

**Deliverables:** controlled interventions, provider additions, support matrix and comparison. **Non-goals:** every model/provider, embedded large models, treating generative inpainting as trusted truth. **Blockers:** access/hardware; accurately separate mock from live support.

## M4 — Validated reliability metrics

**Objective/scope:** defensible metrics/populations/uncertainty. Dependency: M3. Components: versioned metric registry, statistical analysis, pathological fixtures and validation report.

- [ ] Implement full methodology with metric IDs/versions, eligible populations, numerators/denominators and explicit unavailable results.
- [ ] Separate operational coverage from scientific outcomes; reconcile invalid/refused/failed/abstained counts.
- [ ] Add paired contrasts, conditional/unconditional results, image-clustered confidence intervals and repeated-response summaries.
- [ ] Add bounded object-presence metrics and localization where annotation supports it.
- [ ] Validate faithfulness with held-out/alternative interventions, not the ranking's own scores.
- [ ] Test known relevant/irrelevant dependencies, image-ignoring, always-answer, always-abstain and intermittently failing models.
- [ ] Recompute metrics from stored observations without inference; evaluate available real-pilot artifacts.
- [ ] Keep calibration optional and restricted to suitable labeled probabilities; no unjustified composite reliability score.

**Acceptance:** hand-calculated results match; zero denominators unavailable; populations reconcile; clustered resampling preserves dependence; pathological failures appear as expected; versions permit reproducible offline recomputation.

**Tests:** exhaustive small confusion matrices, empty/all-failure sets, repetition grouping, exclusions, signed effects, bootstrap behavior and metric regression.

**Deliverables:** validated metrics/specification, uncertainty-aware reports, method validation evidence. **Non-goals:** universal hallucination detection, causal proof, default LLM judges. **Blockers:** ambiguous annotations excluded transparently, not guessed.

## M5 — Real-data benchmarks and durable experiments

**Objective/scope:** reproducible experiments beyond demonstration. Dependency: M4 plus dataset rights/access. Components: curated loader/manifests, SQLite state, cache/resume, exports and benchmark docs.

- [ ] Select/license-audit roughly 50 reviewed real-image questions with source IDs, checksums, rights, evidence, condition answerability, splits and frozen selection rules.
- [ ] Add a primary loader and abstention-oriented subset where suitable; do not commit source images without redistribution permission.
- [ ] Add transactional SQLite execution state, atomic artifacts, schema migration and corruption detection.
- [ ] Separate request fingerprint/observation/attempt identity; implement resume, fresh replication, cache invalidation, bounded concurrency and cancellation.
- [ ] Handle uncertain remote completion explicitly; do not promise exactly-once billing/execution.
- [ ] Validate aliases, paths, unknown fields and artifact versions; add comparison compatibility checks.
- [ ] Export portable JSON/CSV and protocol-complete report. Add VLMEvalKit import/export only for a concrete useful comparison.
- [ ] Execute the real benchmark on approved real models and retain traceable artifacts.

**Acceptance:** interrupted runs preserve committed results; changed inputs/settings invalidate cache; new repetitions are independent observations; failure/cancel/uncertain statuses survive recovery; dataset hash mismatch fails; rights/selection documented; real results trace to raw evidence.

**Tests:** interrupted writes/recovery, competing claims, atomic replacement, corrupted artifacts, migrations, cache identity, path traversal and loaders. No standard tests download external datasets.

**Deliverables:** curated benchmark, durable runner, portable real results and benchmark guide. **Non-goals:** distributed workers, remote database, arbitrary downloading. **Blockers:** data rights/access, annotation ambiguity or budget; infrastructure proceeds independently, real-data criteria remain blocked if needed.

## M6 — Comparison dashboard and reporting

**Objective/scope:** inspect experiments without notebooks. Dependency: M5. Components: local run API/jobs, React components, export/reporting and E2E tests.

- [ ] Add run browsing, side-by-side conditions/responses, evidence overlays and failure filters.
- [ ] Display raw/normalized answers, denominators, uncertainty, operational coverage and incompatible protocols.
- [ ] Add local job/progress/cancel endpoints around the shared engine.
- [ ] Add safe privacy-aware JSON/CSV/HTML export, including escaping and spreadsheet-formula safety where applicable.
- [ ] Split components; introduce TypeScript for new contract-heavy code if justified, not as an unrelated rewrite.
- [ ] Add accessible loading/empty/error/cancelled states and mock-driven Playwright workflows.

**Acceptance:** user runs an experiment, inspects failures, compares compatible results and exports evidence; pending/cancelled work never appears complete; mismatches prevent default ranking; model text is untrusted; historical schema/metric versions remain visible.

**Tests:** component behavior, API lifecycle, accessibility, export escaping, comparison compatibility, E2E cancellation/failure and production build.

**Deliverables:** dashboard and portable reports. **Non-goals:** accounts, multi-tenancy, public paid inference. **Blockers:** none requiring paid services; verified recorded fixtures support development.

## M7 — Validation and public release

**Objective/scope:** credible installable release and empirical evidence. Dependency: M6 and approved experiment resources. Components: release artifacts, packaging, reports, support matrix and optional CPU container.

- [ ] Freeze/run release protocol on approved real models; publish actual results, uncertainty, limitations and provenance when publication is authorized.
- [ ] Audit rights/notices, sensitive artifacts, dependencies and security boundaries.
- [ ] Validate clean Windows/Linux package install, built-package CLI and documented examples.
- [ ] Finalize platform/model validation matrix and measured performance/resource guidance.
- [ ] Add CPU Docker only if useful; Compose only for a real multiservice requirement.
- [ ] Establish one package-version source, changelog, accurate CITATION.cff and release notes; never invent authorship/DOI.
- [ ] Prepare versioned artifacts and release candidate. Public visibility changes, registry publishing and release publication require explicit authorization consistent with the user's merge workflow.

**Acceptance:** documented local results reproduce within declared tolerances; claims trace to evidence; install/build/E2E checks pass; no unresolved critical rights/security issue; mock-only support labeled; release contents exclude private data/secrets.

**Tests:** full regression, clean installation, optional container smoke, real-provider validation, distribution contents and report reproduction.

**Deliverables:** release candidate, empirical report, distribution/citation/release docs. **Non-goals:** unrestricted hosted inference. **Blockers:** live resources, rights, publishing permissions or private-repository release decision; do not fabricate substitutes or make a private repository public implicitly.

## Practices introduced only when useful

M0: PR template, practical security policy, locked updates and scoped platform checks. M1: schemas, artifact versions, semantic regressions and installed-package test. M2/M3: shared adapter contracts, mock HTTP integration and validation matrix. M5: benchmark extension guide, durable migration and exact upstream provenance for any copied code. M7: issue forms if useful, changelog, citation metadata and release policy.

Create THIRD_PARTY_NOTICES.md when code is actually adapted, not as an empty ceremony. Prefer uv/npm commands over an extra task runner until orchestration demonstrates a need. Defer documentation websites/translations and automated upstream synchronization. These choices can evolve through approved decisions without weakening the operating rules.
