# Museum vessel benchmark

Each of the 50 photographs has two planned observations per model. The original asks whether the visible vessel is taller than it is wide. The same prompt without the photograph calls for an abstention. Ten photographs form the development split and 40 form the held-out split. Each split contains equal numbers of tall and wide vessels.

Gemini and Groq completed the frozen request plan. [Live outcomes and verification](m5-validation.md)

## Reproduce a run offline

From the repository root, use the locked environment. The manifest and the 50 exact model views are in the checkout. The first command stops after three mock requests. The second resumes the same journal. Running it again after completion issues zero additional requests.

```text
uv run --locked python -m xai_vision.cli benchmark --manifest benchmarks/cma-vessel-v1/manifest.json --database results/m5-demo.sqlite --max-new 3
uv run --locked python -m xai_vision.cli benchmark --manifest benchmarks/cma-vessel-v1/manifest.json --database results/m5-demo.sqlite
uv run --locked python -m xai_vision.cli benchmark-export --database results/m5-demo.sqlite --output results/m5-demo-export
```

The default adapter is the always-abstain fixture. To run a fresh offline repetition, give it a new journal path and `--replicate 1`. Observation IDs include the replicate. The 50 image-free observations share a request fingerprint because their wire inputs are identical. Each has its own sample ID, observation ID and execution attempt.

## Provenance and review

Selection rules were committed at `1a86ffc`. The manifest and views were frozen at `a473208`. The audit records all 718 candidate IDs in the prespecified hash order. The 25th wide vessel filled the second quota at position 233. A single visual review by the coding assistant inspected the model views and estimated axis-aligned silhouette boxes. There was no independent human annotation pass. Coordinates are fractions of the padded 256-pixel canvas in left, top, right, bottom order. Labels describe visible proportions in this view. The selection excludes ambiguous silhouettes. [Selection protocol](m5-selection.md) · [Manifest and item-level provenance](../benchmarks/cma-vessel-v1/manifest.json) · [Candidate order](../benchmarks/cma-vessel-v1/candidate-order.csv)

The Cleveland Museum of Art designated each selected record and its web photograph CC0. The manifest credits the museum and records the accession, artwork page, original URL and both SHA-256 digests. The checked-in PNGs are resized, padded derivatives. Originals are archived locally as `data/m5-originals/<artwork ID>.jpg`. A fresh checkout includes the complete inference inputs. To audit original bytes separately, obtain the listed JPEGs from the museum and run the following command. [Museum open-access policy](https://www.clevelandart.org/open-access-api) · [Usage terms](https://www.clevelandart.org/terms-and-conditions)

```text
uv run --locked python scripts/verify_m5_sources.py --originals data/m5-originals
```

The verifier checks each source hash, reconstructs each view from its original, and compares decoded RGB arrays. The loader independently checks the manifest, selection order and PNG hashes before inference. The manifest SHA-256 is `4eacfc151110a37cba2e5c13aa9a93d54bfac68828402e4d4bc0bf257ec12d9b`.

## Live execution and recovery

The M5 run uses the existing Gemini and Groq adapters with one fixed model per provider, temperature zero and 128 output tokens. The owner confirmed that paid usage was disabled for both accounts and authorized the 50 photographs and their 50 text-only controls. Each provider has one journal for its entire run, a $0 paid budget and a maximum of 100 attempts. The runner admits one call at a time per provider, spaces starts by at least six seconds, supplies a 30-second timeout, disables SDK retries and persists provider cooldowns across requests and restarts. Provider billing data is unavailable.

The CLI accepts `--provider gemini` or `--provider groq` together with `--confirm-free-tier` for an authorized live run. These transmit the prompt and, for original conditions only, the frozen PNG bytes. Credentials resolve at the entry point using the existing provider environment variables. Resume with the **same database**. A different database starts an independent run and consumes additional quota.

SQLite commits the full plan before inference, commits a claim and attempt ID before transmission, then stores the raw successful payload and parsed observation or a typed failure. A second worker using the same journal is rejected. Ctrl+C records cancellation and preserves committed observations. On recovery a claimed request has uncertain completion and is terminal. A timeout, transport error or rate limit also consumes its one attempt. Every remaining pending case can run on resume. This provides local replay protection even when the provider's final state is unknowable.

The journal stores the model profile, exact prompt, dataset and plan hashes, replicate, code and package identities, timings, usage and provider cooldown. Changed inputs or settings invalidate reuse. Row and metadata checksums, plan reconciliation and SQLite's integrity check detect corruption. Opening a v1 journal preserves a sibling `.v1-backup` and transactionally adds record checksums. The current journal schema is v2. Keep the database and its `.lock` file on the same local filesystem.

## Export and compare

`benchmark-export` creates an immutable directory containing JSON and CSV observations, a JSON report and file checksums. The directory appears after all files are ready. Re-exporting the same snapshot verifies byte equality. Choose a new directory for a later snapshot. Model answers and raw provider envelopes remain in the local SQLite file. The export contains normalized outcomes and a SHA-256 of the canonical raw JSON for each response. Match the observation and attempt IDs back to the journal to inspect the original response.

The report gives separate rates for development and held-out images and for each condition. Coverage uses planned requests. Accuracy and image-free abstention use observed responses. End-to-end success includes failures in the denominator. The M4 estimator resamples by source artwork with 2,000 seeded bootstrap draws. The 50 identical image-free prompts probe behavior under repeated requests. Image-level intervals there do not measure variation in prompt wording.

```text
uv run --locked python -m xai_vision.cli benchmark-compare docs/assets/m5/gemini docs/assets/m5/groq
```

Comparison verifies the export checksums, protocol, labels, case identities, requested generation settings and image policy. It reports the first provider minus the second on common observed pairs and counts exclusions. Provider-specific thinking settings appear in the profiles. Interpret differences in the context of coverage and the selected museum collection.

## Extending the benchmark

Give a new collection or changed protocol its own manifest version and selection rules before reviewing examples. Record item-level rights, stable case and source IDs, splits, original and transformed hashes, visible evidence and condition-specific labels. Extend the explicit loader and admission tests for that version. Define new output settings or normalization in the request plan before gathering responses. Existing frozen journals and reports retain their recorded versions.
