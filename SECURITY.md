# Security

## Supported versions

XAI-Vision is a pre-release project. Security fixes go to the latest `main` only. Older
commits and candidate builds are not patched.

## Reporting a vulnerability

Report it privately through GitHub: open the repository's **Security** tab and choose
**Report a vulnerability**. If that button is missing, open an issue that asks for a private
contact route and says nothing about the problem itself.

Include the commit or version, the steps to reproduce it and the impact you expect. Do not post
credentials, private images or exploit details in a public issue. This is a small project, so
no response time is promised.

If a credential was exposed, revoke or rotate it first. Deleting a file does not undo exposure.

## Security model

XAI-Vision is a local development application, not a hardened public inference service.
Bind to loopback. The API accepts single-frame JPEG/PNG, limits upload files to 10 MiB,
whole request bodies to 11 MiB before multipart parsing, decoded images to 20 million
pixels / 8192 pixels per side, and permits one analysis at a time per process (503 on
contention). Run one worker with Uvicorn's connection/concurrency limit; do not expose
it publicly without authentication, ingress limits, timeouts, and a deployment review.

The classifier API runs locally. First use downloads official torchvision weights;
no uploaded image is sent to an external model provider. The opt-in multimodal and
benchmark commands send prompts with synthetic images or the bundled museum photographs
to the selected provider, and only after you explicitly confirm external use and a free
tier or spending limit. Never load unreviewed model code or untrusted serialized
checkpoints. Do not disable TLS verification.

Provider credentials stay in the process environment or an ignored local `.env`
loaded explicitly by uv. Keep keys out of command-line arguments, frontend variables,
JSON experiment configuration, logs and reports. `.env` is plaintext: restrict local
access and keep it out of shared backups. Never dump the environment or enable SDK/HTTP
debug logging when sharing diagnostics. Raw successful responses are private local
artifacts and need review before export; error bodies and authorization headers are
excluded from normal errors and artifacts. See [setup](docs/multimodal-experiments.md#external-providers).

## Checks and repository controls

Install the Gitleaks pre-commit hook with `uv run --locked pre-commit install`.
The pinned upstream hook builds its scanner with Go (pre-commit can provision its
language environment). The same scanner runs once in CI over Git history with
redacted output. Narrow documented false positives only; never bypass real findings.

Use `uv run --locked pip-audit` and `npm audit` in `frontend/` when reviewing dependency
updates. These network-backed advisory checks supplement locked installs and tests;
do not apply forced fixes blindly. Dependabot covers uv, npm and pinned Actions.

Local and CI Gitleaks need no commercial license. CI uses read-only permissions and pinned
action commits, and untrusted PR code receives no secrets.
