# Changelog

## Unreleased

### Added

- The `leading-answer-1.0` parser, which accepts an answer at the start of a longer reply and counts a request for a missing image as an abstention. The strict `bounded-token-1.0` parser is unchanged.
- Options for the `benchmark` command: `--max-completion-tokens`, `--timeout-seconds`, `--interval-seconds` and `--prompt-version answer-first-1.0`. The defaults keep the earlier settings, so existing journals resume unchanged.
- The pre-registered [M8](docs/m8-protocol.md) and [M9](docs/m9-protocol.md) protocols, with the scripts that ran and analyzed them.
- The [M8](docs/m8-results.md) and [M9](docs/m9-results.md) results. M8 gave no usable accuracy estimate. In M9, held-out image accuracy was 35 of 37 for Gemini and 27 of 34 for Groq, and every observed image-free control was answered "unknown".

### Changed

- Reorganized the documentation for outside readers, with a shorter README, new figures and a single [results history](docs/results.md).

## 0.3.0rc1

Release candidate. It has not been published to a package registry.

- Added the local dashboard for inspecting and comparing museum benchmark runs, downloading reports and starting offline fixture jobs.
- Added the museum benchmark to the installed command line. Existing M5 journals and exports keep their original code, schema and parser versions.
- Groq now prefers `XAI_GROQ_API_KEY`, and falls back to `GROQ_API_KEY` when the project variable is unset.
- Declared the MIT license in the package metadata and added citation information to the source distribution. The Python package contains the engine and command line. The dashboard, examples, museum inputs and saved reports are in the repository.
- Ran the pre-registered [M7 protocol](docs/m7-protocol.md) against both live providers. [Results](docs/m7-results.md)
