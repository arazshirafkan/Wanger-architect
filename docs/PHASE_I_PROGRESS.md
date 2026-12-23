# Phase I — Release Infrastructure Progress

**Status: source tooling and CI simulations are complete. Render staging API is now deployed and readiness-healthy in provider logs. External integrations, durable data services and production acceptance remain incomplete.**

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

## Live API deployment

The first API deployment failed at runtime with exit code 127. The Docker startup command was corrected and the subsequent deployment **dep-dcm4amegekts738bvla0** is now reported **live** by Render.

Application logs show repeated successful HTTP 200 responses from `/api/v1/ready`, with response times generally in the single-digit milliseconds in the sampled provider logs. The deployment uses commit `8ece963c2bbcf146a7736fde28552d8c7a3e98fb`. Exact-commit GitHub Actions completed successfully:
- CI run 51448867912
- CodeQL run 51448867984
- Secret scanning run 51448867950

This is evidence that the API process starts and the configured readiness endpoint responds inside the Render service. Independent external endpoint verification was not completed in this run because the available web inspection path could not retrieve the URL. This must not be presented as complete end-to-end or production acceptance.

## Public static preview (separate from API staging)

A separate Render Static Site is live at https://wanger-architect-public-preview.onrender.com/. It serves only static English/Persian product preview and privacy pages. Its successful deployment does not indicate that sign-in, durable storage or external integrations are operational.

## Automated acceptance evidence

On Phase J exact head 3dc45f067e7c9b66b5043461d1b783a361536fa6, CI passed including backend tests, frontend typecheck/build, 22 browser E2E tests, proxy tests, Ruff, Mypy, Alembic migration round-trip, Docker build, Trivy, isolated PostgreSQL/Redis API boot/readiness, encrypted backup/restore and bounded local k6 simulation. CodeQL, Gitleaks and dependency audit also passed. The later staging-fix commit listed above also passed CI, CodeQL and secret scanning.

Local k6 results are simulation only, not public staging capacity certification.

## Remaining live acceptance gates

- Verify externally from an independent client: TLS, liveness, readiness and representative API routes.
- Connect Cloudflare Pages/Functions or an equivalent same-origin gateway and test its real runtime.
- Configure real dedicated Google OAuth and Telegram test bot; test login and webhook end to end.
- Provision durable S3-compatible document storage; do not use ephemeral local storage for user documents.
- Configure external encrypted backup retention and complete provider-to-provider restore.
- Configure staging monitor and operations alert destination; verify alert receipt.
- Run bounded k6 test against real staging and inspect TLS, cookies, CSRF, headers, proxy rejection and security controls.
- Replace expiring Free PostgreSQL and non-persistent Free Key Value before real-user data is accepted.

No paid resources, payment methods, auto-upgrades or production credentials are authorized. Do not invite users to upload real data until these gates pass.
