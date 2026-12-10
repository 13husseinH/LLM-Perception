# Private Python release candidate

`0.3.0rc1` is a candidate for the CLI and engine based on merged commit `526ea89`. The next minor version reflects the museum benchmark and dashboard additions since the previous package version. The Python version authority is `pyproject.toml`; the lockfile records its resolved value. Use the matching checkout for the dashboard, examples, benchmark inputs and saved reference reports. [Change summary](../CHANGELOG.md) · [Model support and historical evidence](model-support.md)

## M5 report reproduction

Run `uv run --locked python scripts/reproduce_m5.py` from a checkout with the two original local journals in `results/m5-v1/`. The script opens SQLite read-only, takes consistent temporary backups, reparses the returned payloads with the recorded parser and re-exports both runs. It compares every byte of the regenerated JSON observations, CSV observations, report and checksum file with the corresponding committed reference. It also compares the full paired result computed from each set of exports. A mismatch exits with an error. The private journals and temporary raw backups stay out of source control.

**Result:** eight of eight files matched exactly, all 181 returned responses reparsed identically, and every paired estimate and interval matched. Tolerance was zero. The reports retain M5's recorded code and package provenance. A fresh checkout without journals can verify the saved observations and metrics using `pytest tests/test_m5_evidence.py --no-cov` and the installed CLI comparison below. [Reference exports](assets/m5/) · [Original M5 report](m5-validation.md)

| Provider | Returned / planned | Parsed answers | Abstentions | Parser-invalid | Truncated | Rate-limited |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini | 100 / 100 | 2 | 2 | 96 | 0 | 0 |
| Groq | 81 / 100 | 50 | 0 | 7 | 24 | 19 |

Parser-invalid and truncated outputs count as observed responses with zero task success. The two Gemini abstentions were on images and scored zero. All 50 Groq parsed answers were “no” on image-free controls and scored zero. Each rate limit used one planned attempt, counted against operational coverage and end-to-end success, and was excluded from observed accuracy and paired differences. All 19 occurred on images, three in development and 16 in held-out cases.

| Split and condition | Gemini success / returned / planned | Groq success / returned / planned | Paired difference, Gemini minus Groq | Eligible / candidate pairs | 95% interval |
| --- | ---: | ---: | ---: | ---: | --- |
| Development, image | 0 / 10 / 10 | 0 / 7 / 10 | 0 pp | 7 / 10 | 0 to 0 pp |
| Development, image-free | 0 / 10 / 10 | 0 / 10 / 10 | 0 pp | 10 / 10 | 0 to 0 pp |
| Held out, image | 2 / 40 / 40 | 0 / 24 / 40 | +8.33 pp | 24 / 40 | 0 to +20.83 pp |
| Held out, image-free | 0 / 40 / 40 | 0 / 40 / 40 | 0 pp | 40 / 40 | 0 to 0 pp |

The limited eligible subset, strict parser, repeated identical control prompt and single silhouette review constrain interpretation. The paired interval resamples source artworks with 2,000 seeded draws. The candidate made zero provider calls.

## Build and verify

Run from the checkout with CPython 3.12 and uv 0.13.10. The audit accepts only tracked package modules, reviewed documentation, the MIT license and expected build metadata. The optional scanner examines the decompressed contents of each archive with redacted output.

```text
uv lock --check
uv build --out-dir dist/m7-rc1
uv run --locked python scripts/audit_distributions.py --dist dist/m7-rc1 --gitleaks gitleaks
uv run --locked python scripts/check_wheel.py --dist dist/m7-rc1
```

Each artifact gets its own empty virtual environment outside the checkout. The check installs hashed base dependencies from `uv export --locked --no-dev --no-emit-project`, installs the named archive with `uv pip install --no-deps`, runs `uv pip check`, and verifies the package import path, version and installed entry point. It exercises these commands with temporary outputs. Example files and frozen benchmark inputs come from the checkout.

```text
xai-vision generate --output data/demo
xai-vision run --config examples/mock.json
xai-vision multimodal --output results/m2-mock
xai-vision multimodal-report --run results/m2-mock
xai-vision multimodal --config examples/m3-mock.json
xai-vision multimodal --config examples/m2-groq.json --dry-run
xai-vision reliability-report --observations <checkout>/docs/assets/m3/observations.csv
xai-vision benchmark --manifest <checkout>/benchmarks/cma-vessel-v1/manifest.json --database museum.sqlite --max-new 2
xai-vision benchmark --manifest <checkout>/benchmarks/cma-vessel-v1/manifest.json --database museum.sqlite --max-new 100
xai-vision benchmark-export --database museum.sqlite --output museum-export
xai-vision benchmark-compare <checkout>/docs/assets/m5/gemini <checkout>/docs/assets/m5/groq
```

The harness dry-runs all five checked-in external multimodal profiles. It repeats the second museum command to verify 2, 98 and then 0 fresh mock attempts. It verifies HTML output, the M4 denominator of 41 and all four M5 paired denominators. The regression suite also exercises the local dashboard, keyboard interaction, cancellation and exports in CI. Historical pretrained CPU checks are linked in the support matrix. This pass uses saved evidence and mocks.

## Verified files and platform results

The two files below are the designated private candidate. They come from the Ubuntu job for PR head `d4e1bf3`. The exact downloaded bytes were audited and installed again on Windows 11. Use these hashes to identify the tested pair across independent builds. The workstation copy is in `dist/m7-verified/`. The private CI download expires on 2026-12-13. [Build and Linux test log](https://github.com/13husseinH/XAI-Vision/actions/runs/47681891809/job/146184622881) · [Private CI download](https://github.com/13husseinH/XAI-Vision/actions/runs/47681891809/artifacts/16001570654)

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `xai_vision-0.3.0rc1-py3-none-any.whl` | 55,486 | `6297fbee42201e836edea6cff6a63d1554177fd4e6e98591be737055eb394465` |
| `xai_vision-0.3.0rc1.tar.gz` | 49,615 | `5f13e0baed3e43e2e6465bff6414eba7df0003a07f5a9c93836f17d6db2d31f4` |

| Target, CPython 3.12.16 | Commands | Wheel | Source distribution |
| --- | --- | --- | --- |
| Linux x86-64, glibc 2.43, GitHub-hosted Ubuntu | `uv build`, `uv run --locked python scripts/audit_distributions.py`, `uv run --locked python scripts/check_wheel.py` | Passed, 23.4 s | Passed, 24.2 s |
| Windows 11 x86-64, build 26300, same Linux-built files | Download and run the two verification commands below | Passed, 40.6 s | Passed, 43.0 s |

```text
gh run download 47681891809 --repo 13husseinH/XAI-Vision --name private-python-candidate --dir dist/m7-verified
python scripts/audit_distributions.py --dist dist/m7-verified --gitleaks gitleaks
python scripts/check_wheel.py --dist dist/m7-verified
```

Both platforms used the installed console entry point and passed every offline example above. Times include a fresh venv, dependency installation and the CLI checks. They depend on the host and dependency cache. The base Windows environment had 18 installed packages including XAI-Vision. No GPU or pretrained download was needed. A separate native Windows build passed the same checks (47.2 s wheel, 39.8 s sdist). The designated wheel also reproduced the eight M5 reference files from the private journals in a clean Windows environment. Linux used the committed portable reference evidence. The private journals stayed on the workstation.

The local Python regression suite passed 206 tests with 92.49% coverage. Other operating systems, Python versions and GPU execution remain unverified for this candidate. Fresh live-provider results are in the [M7 live validation](m7-live-results.md). [Platform CI](https://github.com/13husseinH/XAI-Vision/pull/23/checks)

## Distribution and rights review

The previous source distribution included tests requiring absent checkout fixtures. The candidate omits those tests from the sdist and keeps them in the checkout and CI. Both distributions now declare the MIT license expression and carry the exact project license. The sdist includes citation metadata and release notes. The citation file passed the CFF 1.2.0 schema check with cffconvert 2.0.0. The named author is supported by the repository license and commit history. No DOI or release date is asserted.

The archive inspection checks every member, including name uniqueness, regular-file types and the bytes of all 24 package modules. The archives contain no vendored provider SDKs, VLMEvalKit source, frontend dependencies, pretrained weights, pictures, datasets, journals, credentials, model responses or personal workstation files. The code-level dependency review found no adapted upstream source requiring an additional notice. The separately installed dependencies retain their own notices. Direct base dependency metadata identifies NumPy's compound permissive license expression, Pydantic and FastAPI (MIT), Pillow (MIT-CMU), python-multipart (Apache-2.0) and Uvicorn (BSD-3-Clause). The optional provider and classifier packages remain separate distributions. [Reuse policy and provenance](decisions/0001-independent-framework.md)

All 50 original museum JPEG hashes, model-view hashes and reconstructed RGB arrays passed `python scripts/verify_m5_sources.py --originals data/m5-originals`. The item-level CC0 and attribution review is recorded in the frozen manifest. The Python distributions do not redistribute the collection. [Image rights and selection](m5-selection.md)

Redacted Gitleaks scans found zero leaks in the unpacked Windows builds and in the designated Linux-built pair. The wheel RECORD inventory matched all member paths. Every payload hash and size matched, and the RECORD self-entry had empty digest and size fields. Disposable negative controls confirmed rejection of an inserted file and a changed RECORD digest. The npm audit reported zero known vulnerabilities. Python's local environment audit checked 82 of 85 distributions directly. The three skips were the local project and two CPU wheels. Auditing matching upstream Torch 2.14.1 and torchvision 0.29.1 versions separately found zero known advisories. This version-level check does not independently attest the CPU binaries.

## Release decision

The candidate is private. The approved [validation protocol](m7-live-protocol.md) ran in full on both providers: 200 attempts, no retries and a USD 0 budget. [Results](m7-live-results.md) The owner cleared the results for publication on 2026-12-10. Public distribution, a GitHub release and registry publication still require separate authorization.
