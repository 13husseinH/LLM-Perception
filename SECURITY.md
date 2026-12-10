# Security

## Report a vulnerability

Open the repository's **Security** tab and choose **Report a vulnerability**. If that button is missing, open an issue asking for a private contact, without describing the problem.

Include the version or commit, the steps to reproduce it and the likely impact. Don't post credentials, private images or exploit details publicly. If a credential was exposed, revoke it first.

Only the latest `main` receives security fixes. There is no guaranteed response time.

## Local use only

XAI-Vision is a local development tool. Bind the backend to `127.0.0.1` and run one worker. Don't expose it publicly without authentication, request limits and a security review.

The backend accepts single-frame JPEG and PNG files up to 10 MiB, 20 million pixels and 8,192 pixels per side. It runs one analysis at a time.

## Data sent to providers

Classifiers and the dashboard run locally. Images you upload are not sent to a model provider. The `multimodal` and `benchmark` commands can send prompts and their own test images to a provider, but only after you explicitly confirm it.

## Credentials

- Keep provider keys in environment variables or an untracked `.env` file.
- Never put keys in command arguments, configuration files or `VITE_` variables, which are visible in the browser.
- Review raw model replies and logs before sharing them.

## Automated checks

Gitleaks scans for secrets before each commit and in CI. Dependabot monitors dependencies. CI uses read-only permissions and pinned actions.
