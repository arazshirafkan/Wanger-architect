# Phase I — Release Infrastructure Acceptance

## Automated acceptance implemented

- [x] Staging topology and free-tier candidate matrix documented.
- [x] Render staging Blueprint remains isolated, Free-only, Frankfurt and auto-deploy disabled.
- [x] Docker image includes runtime migrations and document-processing tools.
- [x] CI boots the built API container against disposable PostgreSQL and Redis.
- [x] Container liveness returns HTTP 200.
- [x] Container readiness verifies PostgreSQL and Redis connectivity.
- [x] PostgreSQL custom-format backup is encrypted with GPG AES-256.
- [x] Backup checksum is generated and verified before restore.
- [x] Restore refuses non-staging targets, requires explicit confirmation and a database ending in `_restore`.
- [x] Restore refuses a target containing user tables/views/sequences.
- [x] CI restores to a separate disposable database and verifies a known record.
- [x] Synthetic monitor checks liveness/readiness, records latency/request ID and can deliver a generic HTTPS webhook alert.
- [x] Application-level unhandled-error alerting is optional, HTTPS-only, rate-limited and tested to exclude exception contents and user payloads.
- [x] Scheduled monitor safely skips until the staging URL is configured.
- [x] Bounded k6 workflow requires HTTPS staging hostname and typed confirmation; maximum load is five VUs for two minutes.
- [x] CI runs the same k6 checks against the local ephemeral API with a separate localhost-only confirmation mode.
- [x] Manual Cloudflare Pages staging deploy workflow validates a staging-named project and OAuth client, and deploys only from main to the staging branch.
- [x] Manual Render API deploy workflow validates the HTTPS deploy-hook host/path against the staging service ID and requires typed confirmation.
- [x] CodeQL security-extended analysis configured for Python and JavaScript/TypeScript.
- [x] Gitleaks full-history secret scan configured for PRs, main pushes and weekly runs.
- [x] Trivy scans the built Docker image and fails on fixable HIGH/CRITICAL OS or library vulnerabilities.
- [x] Staging HSTS and X-Content-Type-Options response headers are covered by backend tests.
- [x] Existing backend/frontend dependency audit and security-header tests remain in CI.

## Exact-head CI evidence

Commit `69c44f2` passed CI: 237 backend tests (3 non-blocking warnings), 22 Playwright tests, 8 Pages proxy tests, Ruff, Mypy, Alembic migration round-trip, Docker build, Trivy, local staging boot/readiness, encrypted backup/checksum/restore and bounded k6 simulation. Gitleaks, CodeQL and dependency audit passed. The local k6 run recorded 3,284 checks with 0 failures and p95 2.98 ms under at most 2 VUs for 4 seconds; it is not a real staging load test.

[CI run](https://github.com/arazshirafkan/wanger-architect/actions/runs/51439226607) · [Gitleaks](https://github.com/arazshirafkan/wanger-architect/actions/runs/51439226489) · [CodeQL](https://github.com/arazshirafkan/wanger-architect/actions/runs/51439226664) · [Dependency audit](https://github.com/arazshirafkan/wanger-architect/actions/runs/51439226582)

## Live-provider acceptance not yet passed

Provider inventory verified on 24 December 2026: the repository's `render.yaml` now declares a manual-deploy-only Free Frankfurt API service and adoption of the two existing data stores. The Blueprint was approved and applied, creating the Free Frankfurt API service and adopting the two existing data stores. The first deployment built but failed at runtime with exit code 127; live API acceptance is still blocked. Its Google/Telegram values are intentionally invalid placeholders and do not pass provider acceptance. Render Free PostgreSQL `wanger-architect-staging-db` (Frankfurt, PostgreSQL 18, expires 22 January 2027) and Render Free Key Value `wanger-architect-staging-kv` (Frankfurt, persistence off) exist and report `available`. The only Render web service is the unrelated `Wanger-sec`; there is no Wanger Architect API service or Cloudflare Pages project. Blueprint `exs-dcm3li56e07s73c61eeg` has a successful Free-only plan (sync `exe-dcm3lid6e07s73c61fk0`) to adopt the existing data stores and create one Free Frankfurt API service. It has not been approved or applied. The database IP allowlist is empty, so the provider's read-only SQL tool could not connect; the allowlist was not changed. These datastores are temporary test resources, not a deployed or durable staging environment.

- [ ] Provision Cloudflare Pages staging and execute Pages Function in its real runtime.
- [ ] Repair the Render staging API runtime failure (exit code 127), then confirm HTTPS/TLS, health and readiness. The current connected workspace has no approved Blueprint or Wanger Architect API service.
- [ ] Provision isolated Neon PostgreSQL and Upstash Redis and connect using provider-side secrets.
- [ ] Configure staging Google OAuth and dedicated Telegram test bot; complete real login and webhook tests.
- [ ] Select an approved S3-compatible object store; no approved free/no-card candidate currently exists.
- [ ] Configure a private external encrypted-backup destination and retention policy; execute a provider-to-provider restore. Render Free Postgres has no managed backup and expires after 30 days.
- [ ] Configure `STAGING_BASE_URL` and operations alert destination, trigger a synthetic failure and verify alert receipt.
- [ ] Run bounded k6 test against actual staging and record p95, error rate and provider quotas.
- [ ] Inspect live TLS/certificate chain, headers, cookie/CSRF behavior and direct-origin proxy rejection in supported browsers.
- [ ] Run manual security review of deployed environment, secret storage, IAM/access and recovery permissions.

## Release decision

**Phase I source/tooling and simulated acceptance can pass CI; real staging/release acceptance remains blocked.** Do not call the product publicly deployed, production-ready, backed up or monitored until live checklist evidence exists. Do not create paid resources, add payment methods, accept paid trials or enable automatic billing to make a test pass.
