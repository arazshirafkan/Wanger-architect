# Phase I — Release Infrastructure Acceptance

## Automated source and CI acceptance

- [x] Staging topology and Free-tier candidate matrix documented.
- [x] Render Blueprint is Free-only, Frankfurt and API auto-deploy disabled.
- [x] Docker image includes runtime migrations and document-processing tools.
- [x] CI boots API container against disposable PostgreSQL and Redis.
- [x] Container liveness and readiness checks pass in CI.
- [x] Encrypted PostgreSQL backup, SHA-256 verification and guarded restore implemented.
- [x] CI restores backup into a separate empty database and verifies a known record.
- [x] Synthetic HTTPS monitoring and optional privacy-minimized webhook alerts implemented.
- [x] Scheduled monitor safely skips when staging URL is absent.
- [x] Bounded k6 workflow includes HTTPS/staging hostname and explicit confirmation guards.
- [x] CodeQL security-extended, Gitleaks full-history, Trivy and dependency audit configured.
- [x] Exact-head Phase J CI passed backend/frontend jobs, tests, Docker, Trivy, isolated staging simulation, backup/restore and k6 simulation.
- [x] Exact-head CodeQL, secret scan and dependency audit passed.
- [x] Staging API runtime deployment is live after correcting the Docker startup command.
- [x] Render readiness endpoint returned HTTP 200 repeatedly in provider application logs.
- [x] Exact deployment commit 8ece963c2bbcf146a7736fde28552d8c7a3e98fb passed CI, CodeQL and secret scanning (workflow runs 51448867912, 51448867984 and 51448867950).

## Provider inventory and live acceptance status

Render resources currently present:
- Free PostgreSQL 18 wanger-architect-staging-db, Frankfurt, available, expires 22 January 2027; no managed backups.
- Free Key Value wanger-architect-staging-kv, Frankfurt, available, persistence off.
- Free Frankfurt API service wanger-architect-staging-api, auto-deploy disabled.
- API URL: https://wanger-architect-staging-api.onrender.com
- Readiness path: /api/v1/ready

The previously failing API deployment was repaired. Render reports deployment dep-dcm4amegekts738bvla0 as **live**, and application logs show repeated successful HTTP 200 responses from /api/v1/ready. This confirms the API process and its readiness check are running; it does not certify every external integration or production requirement.

The API service currently has a public Render endpoint. The PostgreSQL IP allowlist was not modified. Google OAuth and Telegram settings remain invalid staging placeholders and do not pass provider acceptance.

The separate public marketing/preview static site is live at https://wanger-architect-public-preview.onrender.com/. It is static-only and is not the authenticated application.

## Outstanding live-provider gates

- [ ] Verify the API externally from an independent client for TLS, liveness, readiness and representative API routes; the web inspection endpoint could not retrieve the readiness URL during this run.
- [ ] Deploy and test Pages Functions or equivalent same-origin API gateway in its real runtime.
- [ ] Configure real Google OAuth and dedicated Telegram test bot; complete end-to-end sign-in/webhook tests.
- [ ] Provision durable object storage; no approved no-card durable option has passed review.
- [ ] Configure external encrypted backup destination and retention; complete provider-to-provider restore.
- [ ] Configure monitor origin and alert destination; verify a real alert is received.
- [ ] Run bounded k6 test against real staging and record latency, error rate and provider quotas.
- [ ] Inspect live TLS, headers, cookies, CSRF, proxy controls, secrets and access permissions.
- [ ] Replace expiring Free PostgreSQL and non-persistent Free Key Value with approved durable services before real-user data is accepted.

## Release decision

**Phase I source/tooling and CI simulation pass; the staging API is now deployed and readiness-healthy in Render logs, but live provider integration and production acceptance remain blocked.** Do not call the authenticated application production-ready, backed up or fully monitored until the outstanding gates have evidence. No paid resources, payment methods, paid trials or automatic billing are authorized.
