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

## Provider inventory and live acceptance status

Render resources currently present:
- Free PostgreSQL 18 wanger-architect-staging-db, Frankfurt, available, expires 22 January 2027; no managed backups.
- Free Key Value wanger-architect-staging-kv, Frankfurt, available, persistence off.
- Free Frankfurt API service wanger-architect-staging-api, auto-deploy disabled.

The Blueprint was approved and applied. Its first API deployment built but failed at runtime with exit code 127. The API is not live/accepted. The PostgreSQL IP allowlist remains empty because the read-only SQL probe was refused; it was not changed. Google/Telegram values are invalid placeholders and do not pass provider acceptance.

The separate public marketing/preview static site is live at https://wanger-architect-public-preview.onrender.com/. It is static-only and is not the authenticated API or staging application.

## Outstanding live-provider gates

- [ ] Repair API runtime failure (exit code 127), then verify HTTPS, health and readiness.
- [ ] Deploy and test Pages Functions or equivalent same-origin API gateway in its real runtime.
- [ ] Configure real Google OAuth and dedicated Telegram test bot; complete end-to-end sign-in/webhook tests.
- [ ] Provision durable object storage; no approved no-card durable option has passed review.
- [ ] Configure external encrypted backup destination and retention; complete provider-to-provider restore.
- [ ] Configure monitor origin and alert destination; verify a real alert is received.
- [ ] Run bounded k6 test against real staging and record latency, error rate and provider quotas.
- [ ] Inspect live TLS, headers, cookies, CSRF, proxy controls, secrets and access permissions.

## Release decision

**Phase I source/tooling and CI simulation pass; live provider staging and production acceptance remain blocked.** Do not call the authenticated application production-ready, backed up or fully monitored until the outstanding gates have evidence. No paid resources, payment methods, paid trials or automatic billing are authorized.
