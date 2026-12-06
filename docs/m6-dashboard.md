# Local benchmark dashboard

Open <http://localhost:5173/dashboard> to explore the saved Gemini and Groq museum runs. A checkout includes the 50 exact input photographs, reviewed boxes, labels and portable M5 results. The dashboard reads these files locally. Its experiment launcher uses an offline fixture and requires no API key.

## Start the dashboard

Use the supported Python, Node and uv versions in the contributor guide. Run the backend from the repository root in a single worker.

```sh
uv sync --locked
uv run --locked uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, run the frontend.

```sh
cd frontend
npm ci
npm run dev
```

## Inspect a recorded failure

1. Select the Groq run and set **Outcome** to **Rate limit**. The filter matches 19 of 100 planned observations. Select a museum case to see the photograph and its image-free control together.
2. Read the expected answer, normalized answer and recorded outcome for each condition. Toggle the silhouette bounds to see which visible outline the reviewer used. The control was given only the question.
3. Select **Show local raw answers** to read the returned text where a matching local journal exists. For the built-in runs the API opens `results/m5-v1/{gemini,groq}.sqlite` read-only and checks the record checksum, attempt ID and raw-envelope digest. A fresh checkout shows normalized evidence and identifies missing raw text. An operational failure has no returned answer.
4. In **Run metrics**, inspect the development and held-out populations separately. Response coverage uses all planned requests. Task success uses returned responses, including parser-invalid and truncated responses. Success means a correct answer with an image or an abstention on a control. The interval uses the recorded source-artwork bootstrap. The single-run downloads include versioned normalized evidence.

| Saved run | Returned / planned | Parsed answers | Parser-invalid | Abstentions | Truncated | Rate limits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini | 100 / 100 | 2 | 96 | 2 | 0 | 0 |
| Groq | 81 / 100 | 50 | 7 | 0 | 24 | 19 |

## Compare and export

Choose **Compare**, then select the first and second runs. The signed difference is first minus second, measured on cases where both returned a response. For the saved M5 runs the held-out image comparison uses 24 of 40 candidate pairs. The held-out control comparison uses 40 of 40. Coverage and per-run denominators remain visible alongside the difference. Quota failures change the population available for comparison. Identical image-free prompts and one attempt per condition limit interpretation. [M5 validation and limitations](m5-validation.md)

An incompatible selection displays its reason and withholds the paired estimate. Both snapshots must be finished, with matching protocol fields, case identities, labels, image digests, generation and image settings, metric definitions and bootstrap settings. Separate provider and thinking settings remain visible as configuration differences.

Download JSON for structured results, CSV for observation rows or paired estimates, and HTML for a standalone report. The API selects public fields, escapes HTML and neutralizes spreadsheet formula prefixes in text cells. Downloads exclude raw model text, provider envelopes and local paths.

## Run a local experiment

Choose **Run experiment**, select a fixture and start. The shared museum runner commits each of 100 observations to SQLite. Progress counts committed outcomes. **Cancel job** requests a cooperative stop. Inspect the cancelled snapshot to see which requests are still pending. A restarted server reports an abandoned active job as interrupted, with an unknown processed count. One server worker owns one active job at a time. Local job journals and terminal snapshots live under `results/m6/jobs/<id>/`. At 64 saved jobs, move an old terminal job directory to an archive to make room.

To browse another portable M5 export, place its four original files (`report.json`, `observations.json`, `observations.csv` and `checksums.json`) together under `results/m6/imports/<name>/`. Use a lowercase alphanumeric name with optional internal hyphens, up to 48 characters. Refresh **Saved runs**. The catalog reports damaged or unsupported snapshots individually. Imported runs show photographs only when the frozen manifest and the case's image identity match.

## Run API

Routes below are relative to `http://127.0.0.1:8000/api/v1`. Requests must have a loopback host and any supplied browser origin must be local.

| Method and route | Result |
| --- | --- |
| GET `/runs` | Run summaries and individual import errors |
| GET `/runs/{id}` | Versions, aggregate metrics and normalized observations |
| GET `/runs/{id}/cases/{sample_id}?raw=true` | Both conditions, local image reference, reviewed box and optional raw text |
| GET `/samples/{sample_id}/image` | The frozen PNG view |
| GET `/compare?first=gemini&second=groq` | Paired estimates or HTTP 409 with the incompatibility |
| GET `/runs/{id}/export?format=csv` | Single-run JSON, CSV or HTML attachment |
| GET `/compare/export?first=gemini&second=groq&format=json` | Paired JSON, CSV or HTML attachment |
| POST `/jobs` | Start with `{"model":"mock-abstain"}` or `{"model":"mock-constant"}`. Returns HTTP 202 on admission |
| GET `/jobs`, GET `/jobs/{id}` | Status and committed count |
| POST `/jobs/{id}/cancel` | Request cancellation or return the terminal state |

## Verification

The API tests read the committed M5 exports, exercise valid and incompatible pairs, check privacy and escaping, and run the shared engine to both cancellation and completion. React tests cover selection, failures, recovery, progress and downloads. Chromium tests use the local API and Vite, with external browser requests blocked. They exercise both saved providers, fixture jobs, a real download, keyboard recovery and a narrow viewport. On the original workstation, all 181 returned responses matched the local journals. The remaining 19 observations were recorded rate limits. [Development and test commands](../CONTRIBUTING.md)
