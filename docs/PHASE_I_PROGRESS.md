# Phase I — Release Infrastructure Progress

**Status: source tooling and CI simulations are complete. Render staging data stores and API service exist, but the API deployment is not live/accepted. Public static preview is a separate live site.**

## Delivered in source

- Render Blueprint is Free-only, Frankfurt and auto-deploy disabled for the API.
- Encrypted PostgreSQL custom-format backup using GPG AES-256 and SHA-256 integrity verification.
- Guarded staging-only restore helper; requires explicit confirmation, _restore target suffix, checksum validation and empty target.
- CI creates an encrypted backup, restores it into a separate disposable PostgreSQL database and verifies a known record.
- Docker API boots against disposable PostgreSQL and Redis; liveness and readiness are tested.
- Synthetic HTTPS monitor records status, latency and request ID and supports optional generic HTTPS webhook alerts.
- Unhandled 500 alerting is optional, rate-limited and avoids including exception content or user payloads.
- Scheduled monitor safely skips until a staging URL and optional alert destination are configured.
- Manual k6 workflow is capped at five VUs and 120 seconds and requires explicit staging confirmation.
- CodeQL security-extended, Gitleaks full-history scan, Trivy image scan and dependency audit are configured.
- Deployment, recovery, monitoring, alerting, load-test, security and rollback procedures are documented.

## Provider inventory (24 December 2026)

Render workspace contains:
- **wanger-architect-staging-db**: Free PostgreSQL 18, Frankfurt, available, expiry 22 January 2027, no managed backups.
- **wanger-architect-staging-kv**: Free Key Value, Frankfurt, available, persistence disabled.
- **wanger-architect-staging-api**: Free Frankfurt web service, auto-deploy disabled, URL https://wanger-architect-staging-api.onrender.com.

The Blueprint was approved and applied. The API deployment built successfully but failed at runtime with exit code 127. The API is therefore **not accepted as live**. Inspect the Docker entrypoint/start command and runtime logs before retrying. No Cloudflare Pages project is connected. Google OAuth and Telegram settings remain invalid staging placeholders, so real provider login/webhook acceptance has not passed.

The PostgreSQL allowlist remains empty because the provider-side SQL probe could not connect. No allowlist was opened. Render Free PostgreSQL expires and has no managed backup; Redis persistence is off. Neither is approved for real user documents or durable recovery.

## Public static preview (separate from API staging)

A separate Render Static Site is live at https://wanger-architect-public-preview.onrender.com/. It serves only static English/Persian product preview and privacy pages. Its successful deployment does not indicate that the API, sign-in, storage or telemetry backend is operational.

## Automated acceptance evidence

On Phase J exact head 3dc45f067e7c9b66b5043461d1b783a361536fa6, CI passed including backend tests, frontend typecheck/build, 22 browser E2E tests, proxy tests, Ruff, Mypy, Alembic migration round-trip, Docker build, Trivy, isolated PostgreSQL/Redis API boot/readiness, encrypted backup/restore and bounded local k6 simulation. CodeQL, Gitleaks and dependency audit also passed. A later exact head 610c70e2811c3aa30fbb001190f9e57ec792f415 also passed CI, CodeQL, dependency audit and secret scan before merge.

Local k6 results are simulation only, not public staging capacity certification.

## Remaining live acceptance gates

- Repair API exit-code-127 deployment failure and confirm HTTPS, liveness and dependency readiness.
- Connect Cloudflare Pages/Functions or an equivalent same-origin gateway and test its real runtime.
- Configure real dedicated Google OAuth and Telegram test bot; test login and webhook end to end.
- Provision durable S3-compatible document storage; do not use ephemeral local storage for user documents.
- Configure external encrypted backup retention and complete provider-to-provider restore.
- Configure staging monitor and operations alert destination; verify alert receipt.
- Run bounded k6 test against real staging and inspect TLS, cookies, CSRF, headers, proxy rejection and security controls.

No paid resources, payment methods, auto-upgrades or production credentials are authorized. Do not invite users to upload real data until these gates pass.
