# Security

XAI-Vision is a local development application, not a hardened public inference service.
Bind to loopback. The API accepts single-frame JPEG/PNG, limits upload files to 10 MiB,
whole request bodies to 11 MiB before multipart parsing, decoded images to 20 million
pixels / 8192 pixels per side, and permits one analysis at a time per process (503 on
contention). Run one worker with Uvicorn's connection/concurrency limit; do not expose
it publicly without authentication, ingress limits, timeouts, and a deployment review.

The classifier API runs locally. First use downloads official torchvision weights;
no uploaded image is sent to an external model provider. The opt-in multimodal CLI
sends synthetic images/prompts to its selected provider only with explicit external
transmission authorization and bounded free-tier or approved spending policy. Never
load unreviewed model code or untrusted serialized checkpoints. Do not disable TLS verification.

Provider credentials stay in the process environment or an ignored local `.env`
loaded explicitly by uv. Keep keys out of command-line arguments, frontend variables,
JSON experiment configuration, logs and reports. `.env` is plaintext: restrict local
access and keep it out of shared backups. Never dump the environment or enable SDK/HTTP
debug logging when sharing diagnostics. Raw successful responses are private local
artifacts and need review before export; error bodies and authorization headers are
excluded from normal errors and artifacts. See [setup](docs/m2-experiments.md#external-providers).

## Reporting

Do not post credentials, private images, or exploit details in a public issue. Use
GitHub private vulnerability reporting if available/enabled; otherwise request a
private contact route from the maintainer. No private reporting address is assumed.
For an exposed credential, revoke/rotate it; deleting a file does not undo exposure.
History rewriting needs explicit authorization.

## Checks and repository controls

Install the Gitleaks pre-commit hook with `uv run --locked pre-commit install`.
The pinned upstream hook builds its scanner with Go (pre-commit can provision its
language environment). The same scanner runs once in CI over Git history with
redacted output. Narrow documented false positives only; never bypass real findings.

Use `uv run --locked pip-audit` and `npm audit` in `frontend/` when reviewing dependency
updates. These network-backed advisory checks supplement locked installs and tests;
do not apply forced fixes blindly. Dependabot covers uv, npm and pinned Actions.

The repository was verified private during M0. Recommend requiring Python (Ubuntu
and Windows), Frontend, and Secret scan checks plus review before merge, no force
pushes/deletion, and resolved discussions. Availability of private-repository branch
protection/rulesets, secret scanning and push protection depends on the account plan;
verify in repository settings before enabling. No paid feature, settings change or
repository visibility change is authorized implicitly. Local/CI Gitleaks does not
require a commercial Gitleaks Action license. No untrusted PR code receives secrets;
CI uses read-only permissions and pinned action commits.
