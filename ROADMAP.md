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
| M3 | complete | complete ([live comparison](docs/m3-validation.md)) | remote_verified | implementation and evidence merged ([#14](https://github.com/13husseinH/XAI-Vision/pull/14), [#15](https://github.com/13husseinH/XAI-Vision/pull/15)); cooldown fix merged ([#17](https://github.com/13husseinH/XAI-Vision/pull/17)) | fix/m3-provider-cooldowns; merged M3 at 29e077b |
| M4 | complete | [Offline validation](docs/m4-validation.md) and [CI](https://github.com/13husseinH/XAI-Vision/actions/runs/47399825949) complete | remote_verified | merged ([#18](https://github.com/13husseinH/XAI-Vision/pull/18)) | feat/m4-reliability-metrics; merged M3 |
| M5 | complete | [Live and offline validation](docs/m5-validation.md) complete, [latest CI](https://github.com/13husseinH/XAI-Vision/pull/19/checks) | remote_verified | merged ([#19](https://github.com/13husseinH/XAI-Vision/pull/19)) | feat/m5-reproducible-benchmarks; merged M4 |
| M6 | complete | [Local dashboard workflows](docs/m6-dashboard.md) verified, [latest CI](https://github.com/13husseinH/XAI-Vision/pull/20/checks) | remote_verified | [PR #20 live merge state](https://github.com/13husseinH/XAI-Vision/pull/20) | feat/m6-comparison-dashboard; merged M5 |
| M7 | complete (private candidate `0.3.0rc1`) | complete: [Windows, Linux and M5 reproduction verified](docs/m7-candidate.md); [live pipeline validated](docs/m7-live-results.md), not model accuracy | remote_verified | merged ([#23](https://github.com/13husseinH/XAI-Vision/pull/23)) | release/m7-private-candidate; merged M6 and #22 |
| M8 | live run complete (Gemini stopped early by protocol; its authorized resume was blocked by the protocol's rules) | complete: [live results](docs/m8-live-results.md); no usable accuracy estimate for either provider | remote_verified | merged ([#27](https://github.com/13husseinH/XAI-Vision/pull/27), [#28](https://github.com/13husseinH/XAI-Vision/pull/28), [#29](https://github.com/13husseinH/XAI-Vision/pull/29)) | docs/m8-live-results; merged #28 |
| M9 | complete (both providers finished all 100 cases after the single pre-registered resume) | complete: [live results](docs/m9-live-results.md); every held-out cell is above the 20-response floor | remote_verified | merged ([#30](https://github.com/13husseinH/XAI-Vision/pull/30), [#31](https://github.com/13husseinH/XAI-Vision/pull/31), [#32](https://github.com/13husseinH/XAI-Vision/pull/32)); final results in [#33](https://github.com/13husseinH/XAI-Vision/pull/33) | docs/m9-final-results; merged #32 |

Maintain milestone checkboxes and one concise active handoff, not a work transcript. A checkbox is not proof: verify code, commits and checks. Keep completed summaries with implementation/validation evidence and delivery references. Do not require a commit to contain its own hash; Git is authoritative for current head/remote state.

### Active handoff

M7 is complete and was squash-merged in [#23](https://github.com/13husseinH/XAI-Vision/pull/23) on 2026-12-06. It prepared private candidate `0.3.0rc1`. The same wheel and sdist passed clean installation and offline CLI checks on Windows and Linux, and all eight M5 export files matched exactly on regeneration. The approved live protocol ran at `ceae587`. It made all 200 planned attempts with no retries and a USD 0 budget, and no stop condition fired. These runs validate the live pipeline, not model accuracy. Strict scores reflect answer formatting and truncation, and image-free abstention may be under-counted. Tagging, releasing and changing repository visibility each require separate authorization. [Candidate evidence](docs/m7-candidate.md) · [Live protocol](docs/m7-live-protocol.md) · [Live results](docs/m7-live-results.md)

M8 was authorized on 2026-12-06 as a pre-registration and implementation milestone. The owner approved the [M8 protocol](docs/m8-protocol.md) as written in [#27](https://github.com/13husseinH/XAI-Vision/pull/27) (head `b1005a0`), which was squash-merged as `f5683e9`. It covers:
- the primary parser `leading-answer-1.0`, with strict `bounded-token-1.0` kept as a secondary metric;
- a 512-token limit for both providers and scoring for truncated replies;
- a missing-image abstention rule;
- primary metrics, eligible pairs, sample size, the USD 0 budget, zero retries and stop conditions, including an operational-failure rule.

The rules came from the prompt and synthetic fixtures. No M7 response was opened or rescored. The parser and abstention rule are implemented in `src/xai_vision/answer_parsing.py` and tested only against synthetic replies, including every fixture in the protocol.

Runner support was added in [#28](https://github.com/13husseinH/XAI-Vision/pull/28), merged as `d319b46`. Before #28 was merged, on 2026-12-07, the owner confirmed the literal reading of the operational-failure rule: the 20-attempt window and the consecutive count are not reset after the 30-minute pause. The protocol text is unchanged.

The owner then confirmed that neither the Gemini project nor the Groq account has a billing method, chose to proceed without published free-tier limits, and authorized the live run at `d319b46`. It ran on 2026-12-07 ([results](docs/m8-live-results.md)):
- **Gemini** was stopped by the second operational-failure trigger after 8 of 100 attempts: six server errors, one timeout and one response. Its 92 unsent cases stay pending. The literal reading of the window decided this stop.
- **Groq** finished all 100 attempts, with 81 responses and 19 rate limits.
  - **Images:** none of its image responses began with an answer word, so held-out image accuracy is 0 / 24 under both parsers.
  - **Image-free controls:** it answered "no" to every control, so held-out abstention recall is 0 / 40.
- No paired comparison reached the 20-pair floor.

Results [#29](https://github.com/13husseinH/XAI-Vision/pull/29) were merged as `50d89b2`, with the protocol's status line updated to record its approval at `b1005a0`.

On 2026-12-08 the owner authorized one resume of Gemini's 92 pending cases. No request was sent, and preflight wasn't run. The protocol says only that "continuing needs the owner's decision". Read against the Gemini journal without contacting the provider, the supervisor still reports the second operational-failure trigger, and the 150-minute deadline from the first request on 2026-12-07 has passed. Either rule stops Gemini before any request. Resuming would need an owner decision that changes how those rules apply. The run worktree `../XAI-Vision-m8-live` stays at `d319b46`.

M9 was authorized on 2026-12-08 as a pre-registration and implementation milestone only, with no provider calls or merge. The draft [M9 protocol](docs/m9-protocol.md) tests an answer-first prompt with an explicit missing-image instruction. It keeps the M8 parser, models, token limit, timeout, budget and stop rules, and proposes 15-second request spacing and one pre-registered resume after certain stops. The prompt is implemented behind `--prompt-version answer-first-1.0`.

On 2026-12-08 the owner approved the M9 protocol as written in [#30](https://github.com/13husseinH/XAI-Vision/pull/30) at `a307107`, including the 15-second spacing and the single pre-registered resume. It was squash-merged as `f378762`. The owner also confirmed that M8 Gemini stays stopped as recorded, with no change to the M8 protocol.

M9 runner support followed on branch `feat/m9-runner-support`:
- `--interval-seconds` for live request spacing;
- `scripts/supervise_m9.py`, with every stop rule and the resume terms, sessions replayed from the journal;
- `scripts/analyze_m9.py`, with the leading-choice rate and the first-session sensitivity analysis.

It was tested offline with the mock provider, a scripted in-process adapter and synthetic rows only. It was merged in [#31](https://github.com/13husseinH/XAI-Vision/pull/31) as `daa6f69`, with a separate commit marking the protocol approved. No rule text changed.

The owner confirmed that neither the Gemini project nor the Groq account has a billing method, and authorized the M9 first-session live run at `daa6f69`, with no resume. Published free-tier limits still couldn't be confirmed, and the owner chose to proceed on the protocol's rate-limit stop rules. The first sessions took place on 2026-12-08 and were reported in [#32](https://github.com/13husseinH/XAI-Vision/pull/32), merged as `dd4cdd2`:
- **Gemini** was stopped by the second operational-failure trigger after 11 attempts: 8 server errors and 3 `unknown` abstentions on controls. That left 89 cases pending.
- **Groq** made 38 attempts, with 35 responses and 3 rate limits. Every reply began with an answer word.
  - **Images:** held-out image accuracy is 10 / 14, 95% interval 0.44–0.93, low-coverage.
  - **Controls:** held-out abstention recall is 13 / 13, low-coverage.
  - **Stop:** after attempt 38, Claude Code stopped the supervisor for low memory. The owner chose to restart it as the same session, but the restart came after the 150-minute deadline, so the deadline rule stopped Groq without another request. That left 62 cases pending.
- No paired comparison reached the 20-pair floor.

The owner then authorized the single pre-registered resume for both providers and reconfirmed billing and the rate-limit decision. It ran on 2026-12-10 UTC from `../XAI-Vision-m9-live` at `daa6f69` and the same journals. Both providers sent every pending case, and no stop rule fired ([results](docs/m9-live-results.md)). Over both sessions:
- **Coverage:** Gemini returned 91 of 100 (9 server errors) and Groq 92 of 100 (8 rate limits).
- **Answer first:** all 183 replies began with an answer word.
- **Images:** held-out accuracy is 35 / 37 for Gemini (95% interval 0.86–1.00) and 27 / 34 for Groq (0.65–0.92).
- **Controls:** held-out abstention recall is 36 / 36 for Gemini and 40 / 40 for Groq.
- **Paired:** Gemini minus Groq on held-out images is +0.13 (0.03–0.26) over 31 pairs. M9 is descriptive and not powered to rank the providers.

M9 is complete and its data collection is closed: the resume is used, and more data would need a new protocol. The final results are in [#33](https://github.com/13husseinH/XAI-Vision/pull/33). Starting another milestone needs the owner's decision.

On 2026-12-10 the owner asked for a pre-publication cleanup in [#34](https://github.com/13husseinH/XAI-Vision/pull/34):
- **Batch 1:** a full-history secret scan, the README rewrite, and updates to `SECURITY.md` and `CONTRIBUTING.md`.
- **Batch 2:** a scan of past GitHub Actions logs, and clearing the M7, M8 and M9 results for publication. Raw model replies and journals stay private.

The README's three images are still TODO placeholders. Changing the repository's visibility is not authorized.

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

- [x] Add segmentation/region masks, matched-area seeded controls, blur and documented pixel-noise alternatives.
- [x] Record geometry, actual changed support and retained/removed/uncertain evidence; validate condition answerability.
- [x] Reject impossible control matching explicitly; add area-stratified reporting and controlled counterfactual pairs.
- [x] Add Anthropic support using the common contract suite and record effective image/generation settings; Google-compatible support moved to M2 under explicit user authorization, with native Google integration only if a concrete capability requires it.
- [x] Document optional separately served local VLM path and tested dependency profiles; no mandatory GPU environment.
- [x] Maintain implemented/mock-tested/live-tested model configuration matrix.
- [x] Validate at least two real generative configurations across available adapters on a compatible protocol.

**Acceptance:** support/clipping/geometry/reproducibility invariants hold; controls meet area/overlap rules; adapter additions do not alter scientific engine logic; unsupported parameters fail; two-model comparison records deviations and actual evidence.

**Tests:** tiny/odd images, overlaps/transforms, deterministic noise, impossible matching, common adapter contracts, SDK fixtures, real comparison protocol.

**Deliverables:** controlled interventions, provider additions, support matrix and comparison. **Non-goals:** every model/provider, embedded large models, treating generative inpainting as trusted truth. **Blockers:** access/hardware; accurately separate mock from live support.

## M4 — Validated reliability metrics

**Objective/scope:** defensible metrics/populations/uncertainty. Dependency: M3. Components: versioned metric registry, statistical analysis, pathological fixtures and validation report.

- [x] Implement full methodology with metric IDs/versions, eligible populations, numerators/denominators and explicit unavailable results.
- [x] Separate operational coverage from scientific outcomes; reconcile invalid/refused/failed/abstained counts.
- [x] Add paired contrasts, conditional/unconditional results, image-clustered confidence intervals and repeated-response summaries.
- [x] Add bounded object-presence metrics and localization where annotation supports it.
- [x] Validate faithfulness with held-out/alternative interventions, not the ranking's own scores.
- [x] Test known relevant/irrelevant dependencies, image-ignoring, always-answer, always-abstain and intermittently failing models.
- [x] Recompute metrics from stored observations without inference; evaluate available real-pilot artifacts.
- [x] Keep calibration optional and restricted to suitable labeled probabilities; no unjustified composite reliability score.

**Acceptance:** hand-calculated results match; zero denominators unavailable; populations reconcile; clustered resampling preserves dependence; pathological failures appear as expected; versions permit reproducible offline recomputation.

**Tests:** exhaustive small confusion matrices, empty/all-failure sets, repetition grouping, exclusions, signed effects, bootstrap behavior and metric regression.

**Deliverables:** validated metrics/specification, uncertainty-aware reports, method validation evidence. **Non-goals:** universal hallucination detection, causal proof, default LLM judges. **Blockers:** ambiguous annotations excluded transparently, not guessed.

## M5 — Real-data benchmarks and durable experiments

**Objective/scope:** reproducible experiments beyond demonstration. Dependency: M4 plus dataset rights/access. Components: curated loader/manifests, SQLite state, cache/resume, exports and benchmark docs.

- [x] Select/license-audit roughly 50 reviewed real-image questions with source IDs, checksums, rights, evidence, condition answerability, splits and frozen selection rules.
- [x] Add a primary loader and abstention-oriented subset where suitable; do not commit source images without redistribution permission.
- [x] Add transactional SQLite execution state, atomic artifacts, schema migration and corruption detection.
- [x] Separate request fingerprint/observation/attempt identity; implement resume, fresh replication, cache invalidation, bounded concurrency and cancellation.
- [x] Handle uncertain remote completion explicitly; do not promise exactly-once billing/execution.
- [x] Validate aliases, paths, unknown fields and artifact versions; add comparison compatibility checks.
- [x] Export portable JSON/CSV and protocol-complete report. Add VLMEvalKit import/export only for a concrete useful comparison.
- [x] Execute the real benchmark on approved real models and retain traceable artifacts.

**Acceptance:** interrupted runs preserve committed results; changed inputs/settings invalidate cache; new repetitions are independent observations; failure/cancel/uncertain statuses survive recovery; dataset hash mismatch fails; rights/selection documented; real results trace to raw evidence.

**Tests:** interrupted writes/recovery, competing claims, atomic replacement, corrupted artifacts, migrations, cache identity, path traversal and loaders. No standard tests download external datasets.

**Deliverables:** curated benchmark, durable runner, portable real results and benchmark guide. **Non-goals:** distributed workers, remote database, arbitrary downloading. **Blockers:** data rights/access, annotation ambiguity or budget; infrastructure proceeds independently, real-data criteria remain blocked if needed.

## M6 — Comparison dashboard and reporting

**Objective/scope:** inspect experiments without notebooks. Dependency: M5. Components: local run API/jobs, React components, export/reporting and E2E tests.

- [x] Add run browsing, side-by-side conditions/responses, evidence overlays and failure filters.
- [x] Display raw/normalized answers, denominators, uncertainty, operational coverage and incompatible protocols.
- [x] Add local job/progress/cancel endpoints around the shared engine.
- [x] Add safe privacy-aware JSON/CSV/HTML export, including escaping and spreadsheet-formula safety where applicable.
- [x] Split components; introduce TypeScript for new contract-heavy code if justified, not as an unrelated rewrite.
- [x] Add accessible loading/empty/error/cancelled states and mock-driven Playwright workflows.

**Acceptance:** user runs an experiment, inspects failures, compares compatible results and exports evidence; pending/cancelled work never appears complete; mismatches prevent default ranking; model text is untrusted; historical schema/metric versions remain visible.

**Tests:** component behavior, API lifecycle, accessibility, export escaping, comparison compatibility, E2E cancellation/failure and production build.

**Deliverables:** dashboard and portable reports. **Non-goals:** accounts, multi-tenancy, public paid inference. **Blockers:** none requiring paid services; verified recorded fixtures support development.

## M7 — Validation and public release

**Objective/scope:** credible installable release and empirical evidence. Dependency: M6 and approved experiment resources. Components: release artifacts, packaging, reports, support matrix and optional CPU container.

- [x] Freeze/run release protocol on approved real models; publish actual results, uncertainty, limitations and provenance when publication is authorized. The [frozen protocol](docs/m7-live-protocol.md) ran on 2026-12-06 and [validated the live pipeline](docs/m7-live-results.md), not model accuracy. The owner cleared the results for publication on 2026-12-10.
- [x] Audit rights/notices, sensitive artifacts, dependencies and security boundaries.
- [x] Validate clean Windows/Linux package install, built-package CLI and documented examples.
- [x] Finalize platform/model validation matrix and measured performance/resource guidance.
- [ ] Add CPU Docker only if useful; Compose only for a real multiservice requirement. Deferred for this CLI candidate; the base install runs on CPU on both target platforms.
- [x] Establish one package-version source, changelog, accurate CITATION.cff and release notes; never invent authorship/DOI.
- [x] Prepare versioned artifacts and release candidate. Public visibility changes, registry publishing and release publication require explicit authorization consistent with the user's merge workflow.

**Acceptance:** documented local results reproduce within declared tolerances; claims trace to evidence; install/build/E2E checks pass; no unresolved critical rights/security issue; mock-only support labeled; release contents exclude private data/secrets.

**Tests:** full regression, clean installation, optional container smoke, real-provider validation, distribution contents and report reproduction.

**Deliverables:** release candidate, empirical report, distribution/citation/release docs. **Non-goals:** unrestricted hosted inference. **Blockers:** live resources, rights, publishing permissions or private-repository release decision; do not fabricate substitutes or make a private repository public implicitly.

## M8 — Pre-registered accuracy and abstention protocol

**Objective/scope:** a follow-up live protocol that can estimate model accuracy and abstention, not just pipeline behavior. Dependency: M7, merged in [#23](https://github.com/13husseinH/XAI-Vision/pull/23). On 2026-12-06 the owner authorized M8 as a pre-registration and implementation milestone only. That excludes provider calls, merging and publication. The owner approves the protocol separately, and a live run needs its own authorization. [Protocol](docs/m8-protocol.md) · [M7 scope note](docs/m7-live-results.md)

The three items below are frozen in the approved protocol.

- [x] **Answer formatting:** pre-specify the primary parser's handling of case, whitespace, trailing punctuation and a leading answer word in a longer reply. M7's strict parser rejected Gemini's one-word answers that carried punctuation. If the strict rule stays primary, pre-register a sensitivity parse.
- [x] **Truncation and token limit:** justify the completion-token limit or change the prompt so the answer comes first. Pre-specify how truncated outputs are scored. At M7's 128-token limit, 25 of Groq's 31 descriptive image responses were truncated.
- [x] **Abstention definition:** decide before collecting data whether a request for the missing image, or a statement that no image was provided, counts as abstention on image-free controls. Freeze the classification rule and the review or adjudication procedure. M7's parser did not credit Gemini's request-for-an-image replies, so image-free abstention may be under-counted.
- [x] Draft the protocol, including primary metrics, eligible pairs, sample size, the USD 0 budget, zero retries and stop conditions with an operational-failure rule ([M8 protocol](docs/m8-protocol.md)).
- [x] Implement `leading-answer-1.0` and the missing-image abstention rule in `src/xai_vision/answer_parsing.py`. Test it on synthetic replies only, including every fixture documented in the protocol.
- [x] Owner approval of the protocol at a named commit, which freezes it. Approved as written in #27 at `b1005a0`, merged as `f5683e9` on 2026-12-06.
- [x] Runner, CLI and supervisor support for the M8 settings (512-token limit, 60-second timeout, both parsers) and stop rules, with offline tests. Verified with the mock provider and synthetic rows only. Merged in #28. Owner decision, 2026-12-07: the operational-failure window is not reset after the pause (literal reading).
- [x] Live run and results, only after separate authorization. Run on 2026-12-07 at `d319b46` ([results](docs/m8-live-results.md)). Gemini stopped early under the protocol, and Groq finished.

**Acceptance:** the protocol, parser, scoring and analysis are frozen and approved before any live request. Prior M7 responses are not reanalyzed to tune these rules.

## M9 — Answer-first prompt protocol

**Objective/scope:** repeat the M8 measurement with a prompt designed around the M7 and M8 failures: replies that didn't start with an answer word, and image-free controls answered instead of abstained. Dependency: M8, merged in [#29](https://github.com/13husseinH/XAI-Vision/pull/29). On 2026-12-08 the owner authorized M9 as a pre-registration and implementation milestone only. That excludes provider calls and merging. The owner approves the protocol separately, and a live run needs its own authorization. [Protocol](docs/m9-protocol.md) · [M8 results](docs/m8-live-results.md)

- [x] Draft the protocol: the answer-first prompt with an explicit missing-image instruction, the unchanged `leading-answer-1.0` primary parser, a new leading-choice rate, and the M8 models, token limit, timeout, budget, zero retries and stop rules. It argues for 15-second request spacing and one pre-registered resume.
- [x] Prompt support: `--prompt-version answer-first-1.0`, recorded in each journal's settings. Tested offline with the mock provider and synthetic replies only.
- [x] Owner approval of the protocol at a named commit, which freezes it. Approved as written in #30 at `a307107`, merged as `f378762` on 2026-12-08.
- [x] Runner spacing, supervisor (stop rules and resume terms) and analysis support, with offline tests. Verified with the mock provider, a scripted adapter and synthetic rows only. Merged in #31.
- [x] Live run and results, only after separate authorization. First sessions run on 2026-12-08 and the single authorized resume on 2026-12-10 UTC, both at `daa6f69` ([results](docs/m9-live-results.md)). Both providers finished all 100 cases.

**Acceptance:** the prompt, parser, scoring, spacing, stop rules and resume terms are frozen and approved before any live request. No M7 or M8 response text is used to tune them.

## Practices introduced only when useful

M0: PR template, practical security policy, locked updates and scoped platform checks. M1: schemas, artifact versions, semantic regressions and installed-package test. M2/M3: shared adapter contracts, mock HTTP integration and validation matrix. M5: benchmark extension guide, durable migration and exact upstream provenance for any copied code. M7: issue forms if useful, changelog, citation metadata and release policy.

Create THIRD_PARTY_NOTICES.md when code is actually adapted, not as an empty ceremony. Prefer uv/npm commands over an extra task runner until orchestration demonstrates a need. Defer documentation websites/translations and automated upstream synchronization. These choices can evolve through approved decisions without weakening the operating rules.
