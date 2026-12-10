# 0004: Locked tooling

Accepted, 2026-11-27

**Context.** Python dependencies were not locked and there were no automated quality checks.

**Decision.** Use uv and npm with lockfiles. Check code with Ruff, mypy, pytest, ESLint, Prettier, Vitest and Gitleaks. Support Python 3.12 and Node 22.

**Alternatives.** A requirements file, Poetry, several Python formatters, or another JavaScript package manager.

**Consequences.** Local and CI checks share the same configuration. New platforms are supported only after testing. One secret scanner runs before commits and in CI.
