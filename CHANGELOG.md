# Changelog

## Unreleased

- Added the `leading-answer-1.0` parser, which accepts an answer at the start of a longer reply.
- Added `--max-completion-tokens`, `--timeout-seconds`, `--interval-seconds` and `--prompt-version` to the `benchmark` command. The defaults are unchanged.
- Added the [M8](docs/m8-results.md) and [M9](docs/m9-results.md) protocols, scripts and results.
- Rewrote the documentation.

## 0.3.0rc1

Release candidate, not published to a package registry.

- Added the dashboard.
- Added the museum benchmark to the installed command line.
- Groq now uses `XAI_GROQ_API_KEY` first, then `GROQ_API_KEY`.
- Added license and citation information to the package.
- Added the [M7](docs/m7-results.md) protocol and results.
