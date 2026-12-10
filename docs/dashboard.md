# Dashboard

The dashboard shows recorded museum benchmark runs. It includes the Gemini and Groq runs from [M5](m5-results.md) and needs no API key.

![The dashboard showing a museum photograph beside its image-free control](assets/dashboard.png)

In these runs, "parser-invalid" means that the reply broke M5's strict one-word format.

## Start

You need Node 22.12 or a later Node 22 release. Start the backend from the repository root:

```text
uv sync --locked
uv run --locked uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```text
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173/dashboard>.

## Use

- **Inspect:** filter cases by condition or outcome, and see each photograph beside its image-free control.
- **Compare:** see the difference between two runs, on cases where both models replied. Incompatible runs show the reason instead.
- **Jobs:** run the benchmark with an offline test model.
- **Download:** save results as JSON, CSV or HTML. Raw replies are not included.

**Show local raw answers** works only where the private run database is available.

To add a run that uses the default M5 settings, [export it](museum-benchmark.md#export-and-compare) to `results/m6/imports/<name>/`, then refresh the list. Use lowercase letters, numbers and hyphens in the name.

## API

Routes start with `http://127.0.0.1:8000/api/v1`.

| Route | Returns |
| --- | --- |
| GET `/runs` | All runs |
| GET `/runs/{id}` | Metrics and outcomes |
| GET `/runs/{id}/cases/{sample_id}` | Both conditions for one photograph |
| GET `/runs/{id}/export?format=csv` | A download (`json`, `csv` or `html`) |
| GET `/samples/{sample_id}/image` | The photograph |
| GET `/compare?first=gemini&second=groq` | A paired comparison |
| GET `/compare/export?first=gemini&second=groq&format=csv` | A comparison download |
| POST `/jobs` | Starts an offline job: `{"model":"mock-abstain"}` |
| GET `/jobs`, GET `/jobs/{id}` | Job status |
| POST `/jobs/{id}/cancel` | Cancels a job |
