# Dependency maintenance after M1

Reviewed 2026-11-28 against main `5b5fb40` after M1 PR #8. Scope: Dependabot PRs #3–#7 and grouping policy only; no M2 implementation. Existing Git identity/account retained.

## Decisions

| Original PR | Proposed update | Decision and applicability |
| --- | --- | --- |
| #3 | setup-go 6.5.0 → 7.1.0 | Adopt. ESM/toolkit/dependency maintenance and version-resolution improvements; Go 1.25.5 and `cache: false` stay explicit. No new Go features are needed by our scanner. |
| #4 | checkout 4.3.1 → 7.0.1 | Adopt. Moves off the old Action runtime and adds safer fork-checkout defaults. Node 24 runtime needs runner ≥2.327.1; current hosted runners qualify. `persist-credentials: false` remains, and we use `pull_request`, not privileged `pull_request_target`/`workflow_run` execution. No unsafe-checkout opt-in. |
| #5 | setup-node 4.4.0 → 7.1.0 | Adopt. Node 24 Action runtime, current toolkit, version-validation/retry fixes. Project Node remains 22. Removed dummy `NODE_AUTH_TOKEN` fallback is irrelevant: no registry-url, private registry, Yarn Classic or publishing workflow. Explicit npm lockfile caching remains. |
| #6 and #7 | React and React DOM 18.3.1 → 19.3.1 | Adopt **together**, replacing the isolated PRs. Either isolated update produces an incompatible React/renderer peer combination. Matching exact versions and the regenerated lock keep the pair coherent. |

The five old PRs were based on earlier repository state. A single replacement maintenance PR applies their small updates to merged M1 and validates the combined result, avoiding lockfile conflicts and transient mixed React versions on main. Close the originals as superseded only after replacement delivery; their updates are not being rejected. This is one atomic merge, with no intermediate incompatible installation and no dependency on unmerged branches.

## Compatibility and security review

Authoritative upstream sources:

- [checkout changelog](https://github.com/actions/checkout/blob/v7.0.1/CHANGELOG.md) and [v7 README](https://github.com/actions/checkout/tree/v7.0.1): Node runtime/runner requirements, credential storage changes in v6, fork safeguards in v7, and argument escaping fixes in 7.0.1. Container-auth requirements do not affect this workflow.
- [setup-node v7 migration](https://github.com/actions/setup-node/tree/v7.1.0) and [release notes](https://github.com/actions/setup-node/releases/tag/v7.1.0): ESM, auth fallback removal, automatic caching changes across v5/v6, validation/retry fixes. Explicit `cache: npm` and `cache-dependency-path` avoid relying on detection defaults.
- [setup-go v7 migration](https://github.com/actions/setup-go/tree/v7.1.0) and [release notes](https://github.com/actions/setup-go/releases/tag/v7.1.0): ESM/toolkit updates. Its default cache-key change is immaterial with Go caching disabled.
- [React 19 upgrade guide](https://react.dev/blog/2024/04/25/react-19-upgrade-guide), [19.3 release](https://github.com/facebook/react/releases/tag/v19.3.0), and [19.3.1 patch](https://github.com/facebook/react/releases/tag/v19.3.1). The app already uses `createRoot`, function components and the modern Vite JSX transform. No legacy ReactDOM.render/hydrate/findDOMNode, string refs, function defaultProps/propTypes, React internals or react-dom/test-utils imports were found. It does not rely on rethrown render errors or use SSR/RSC. Server transport fixes in 19.3.1 are not evidence of an exploitable vulnerability in this client-only app. Testing Library 16.3.3 declares support for both React 18 and 19.

Action tag references were independently checked with upstream `git ls-remote`; full pins remain:

| Action | SHA |
| --- | --- |
| checkout v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| setup-node v7.1.0 | `949feb2413d6458794dcd2491c4babbbce0c15c1` |
| setup-go v7.1.0 | `d8cbb8045d7f43706b9177cceb36c1f91a6644d5` |

npm registry metadata/integrities were checked. React DOM requires React `^19.3.1`; the existing testing library accepts this pair. The lock diff changes only the React runtime pair, scheduler 0.28.0, and the removal/reclassification of now-unused production dependencies. No forced audit fixes, legacy-peer-deps flag, application rewrite or new feature API is needed. React packages remain MIT licensed. Full Action pins, least-privilege permissions and credential non-persistence remain in force.

## Validation and tradeoffs

- Initial in-place npm resolution warned about the old React 18 peer graph. A subsequent clean install and strict-peer validation establish the final graph instead of ignoring that warning.
- Clean `npm ci`, `npm ls react react-dom`, ESLint, Prettier, all 7 Vitest component tests and production build passed on Windows. App coverage remains 100% statements/lines/functions and 96.42% branches.
- `npm audit` reports zero known vulnerabilities before and after the update. This is planned maintenance, not a claimed emergency fix.
- Production JS increases from approximately 147.88 KB / 48.03 KB gzip to 226.77 KB / 70.81 KB gzip. The roughly 23 KB compressed increase is accepted for the current maintained runtime; no performance improvement is claimed.
- CI now uses `npm ci --strict-peer-deps`. Full Linux/Windows Python and wheel checks, frontend checks and secret scanning must pass on the latest replacement head before merge. Actual run links belong in the PR; no unrun check is claimed here.
- No browser E2E or new empirical model validation claim. Existing UI behavioral coverage and production compilation validate this scoped runtime upgrade; model code and artifacts are unchanged.

## Future update policy

Keep the existing weekly schedule and three-PR-per-ecosystem cap. Group React/React DOM for version updates and separately for security updates; group Vitest with `@vitest/*`, torch with torchvision, and Action updates together. These are related compatibility sets, not one broad cross-ecosystem dependency batch. Major updates still need review and full CI; no auto-merge, broad ignore rules, schedule delay for security fixes or paid services are introduced. Grouping does not guarantee the solver picks a supported torch/torchvision pair; consult upstream compatibility for each proposal. [Dependabot grouping reference](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference#groups).
