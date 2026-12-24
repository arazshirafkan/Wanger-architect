# Phase 26 — Security Audit Report

**Review type:** source-level security and CI configuration review.  
**Date:** 2026-12-24.  
**Baseline:** Phase 25 branch head `f8b3f1c3dbe3dd236cf2f71df00e8bdba8b19d4f`, plus Phase 26 remediation commits.  
**Scope:** authentication/session design, authorization boundaries, secrets/logging, browser security, file handling, audit integrity, AI consent, CI security automation, dependency checks, backup/restore and load-test controls.

This is not an independent penetration test, a provider configuration audit, a compliance assessment or a security certification. No production host was probed.

## Executive summary

The repository has a meaningful set of defensive controls: Google OIDC verification, Telegram initData/webhook validation, hashed opaque session tokens, refresh rotation and replay revocation, browser CSRF protection, server-side admin allowlisting, owner-scoped resource access, audit-event immutability, consent-gated AI processing, upload quotas/signature checks, redacted request logging, CodeQL, Gitleaks, dependency audit and container scanning configured in CI.

The strongest verified automated evidence on the Phase 25 baseline was:
- CodeQL: passed.
- Gitleaks full-history scan: passed.
- Dependency audit: passed.
- Frontend CI: passed.
- Backend CI: failed at strict mypy before tests, Docker/Trivy and later backup/load steps. The failure included seven type errors in the new worker queue/runner code. Phase 26 fixes those typing defects; a fresh run on the Phase 26 head is required before claiming a green pipeline.
- The Trivy image scan is configured but was not reached in the failed backend job. Do not count it as a passed image scan.

## Findings

### F26-01 — Backend CI type-check failure on the Phase 25 baseline
**Severity:** High release blocker (not a demonstrated exploitable vulnerability).  
**Evidence:** The CI backend job on `f8b3f1c3dbe3dd236cf2f71df00e8bdba8b19d4f` failed at `uv run mypy src`. Reported issues were an incompatible SQLAlchemy insert assignment, untyped `rowcount` result access in two queue operations, and unvalidated `object` values passed to `int()` for worker retry counters.  
**Remediation:** Phase 26 explicitly types the SQLAlchemy statement/result boundary and validates job attempt counters before use.  
**Required verification:** Fresh CI on the Phase 26 head must pass mypy and all subsequent backend steps.

### F26-02 — No independent penetration test evidence
**Severity:** High release blocker.  
**Evidence:** Existing auth and webhook tests are unit/integration tests. Prior security review explicitly says no deployment-aware penetration test has been performed. No verified active staging target and scope are available in this repository evidence.  
**Remediation:** Scope and stop conditions are documented in `docs/PHASE_26_ACCEPTANCE.md`.  
**Required verification:** Owner confirms the exact staging hostname and authorizes testing; conduct a bounded test with synthetic accounts/data, then retest findings.

### F26-03 — Provider and production access controls are not independently verified
**Severity:** High release blocker.  
**Evidence:** Source describes a server-side Google-sub admin allowlist and owner checks. Documentation says operator/database privilege separation and a complete admin action policy remain incomplete. Repository evidence does not establish the actual current provider members, tokens, database roles or deployed secret scopes.  
**Remediation:** Added an explicit access review gate.  
**Required verification:** Review provider role inventories and database roles with the owner in the provider consoles; reduce privileges only after approval.

### F26-04 — Browser CSP remains Report-Only
**Severity:** Medium.  
**Evidence:** `frontend/public/_headers` defines `Content-Security-Policy-Report-Only`; actual Google and Telegram embedding origins have not been verified on the live browser origin.  
**Impact:** The policy currently reports violations but does not enforce CSP as a browser boundary.  
**Required verification:** Review reports from the real staging origin and approve a separate enforcement change after compatibility testing.

### F26-05 — File malware scanning and EXIF stripping are absent
**Severity:** Medium.  
**Evidence:** `docs/SECURITY.md` records that image EXIF stripping and malware scanning are not implemented. Upload validation, quotas, random object keys and owner checks exist, but they do not detect malicious file content or remove embedded metadata.  
**Required remediation:** Decide whether to add malware scanning and metadata stripping before accepting untrusted real-user uploads. Do not claim these controls exist.

### F26-06 — Backup/restore evidence is CI-only
**Severity:** High release blocker for recovery readiness.  
**Evidence:** CI exercises encrypted backup/checksum/restore using disposable synthetic PostgreSQL data. Infrastructure documentation says there is no verified off-provider retention and no actual provider-to-provider restore.  
**Required verification:** Create an approved encrypted staging backup, restore into a separate empty staging target, verify records/object references/migration head/readiness, and record RPO/RTO. Never overwrite the active database.

### F26-07 — Live load, restart and alert delivery are unverified
**Severity:** High release blocker for operational readiness.  
**Evidence:** CI runs an isolated local simulation. A manual k6 workflow requires HTTPS, a hostname containing `staging` and typed confirmation, but no live test result is recorded. Worker restart, queue age, provider metrics and alert receiver delivery have not been demonstrated.  
**Required verification:** Owner-approved bounded staging run, followed by a controlled restart/recovery test and private alert delivery check.

### F26-08 — Deployment inventory documentation was inconsistent
**Severity:** Medium.  
**Evidence:** Phase 25 acceptance/progress material described a Render staging API as deployed, while the infrastructure operations inventory said no Wanger Architect API service existed.  
**Remediation:** The Phase 26 read-only Render inventory confirmed the staging API, static preview, Postgres and Key Value resources. The current provider facts are recorded below and in the acceptance checklist.  
**Status:** Repository/provider inventory discrepancy reconciled for the Render workspace. A consolidated operational runbook should still be maintained as resources change.

## Positive controls observed in source

- Google ID tokens are verified for signature, issuer, audience and expiry; verified Google `sub`, not email, is used as the identity key.
- Telegram Mini App initData is HMAC-validated with a freshness window; webhook secret header validation is present.
- Access and refresh credentials are opaque; stored values are SHA-256 hashes. Refresh-token reuse revokes the token family.
- Browser refresh uses HttpOnly/Secure cookie attributes in staging/production and double-submit CSRF validation.
- Admin bootstrap is server-side allowlist based; audit event mutation/deletion is blocked by a database trigger.
- Resource access is intended to be owner-scoped and non-owned resources return 404.
- AI external processing and saved history require separate explicit consent; AI is disabled by default.
- Uploads have size/account quotas, file signature and declared MIME checks, random storage keys, ownership checks and private/no-store downloads.
- Request logs are designed to omit query strings and bodies and redact common credential forms.
- Gitleaks scans full history; CodeQL, dependency audit, npm audit and Trivy image scanning are configured in CI.
- Backup scripts use GPG AES-256 encryption, SHA-256 integrity verification and guarded isolated restore.

These are source/configuration observations. They do not prove that the deployed provider settings match the code.

## Phase 26 remediation performed

- Corrected strict typing around PostgreSQL insert construction and update row-count results in the durable queue.
- Added explicit validation of claimed worker attempt counters before retry calculations.
- Added a detailed acceptance checklist distinguishing source/CI evidence from live provider evidence.
- Added this audit report with severity, evidence, remediation and retest requirements.

## Release recommendation

**Do not declare Phase 26 complete or approve production release yet.** The source-level review is useful and several automated controls are present, but the latest CI rerun, independent staging penetration test, live access review, provider restore, bounded staging load/recovery test and provider inventory reconciliation remain outstanding.


## Render provider read-only audit — 2026-12-24

The owner approved a read-only review of the Render workspace `Araz Shirafkan's Workspace`. No environment values, database contents, logs, access roles or resources were modified.

### Resource inventory observed

- `wanger-architect-staging-api`: public Render web service, Frankfurt, Free plan, one configured instance, auto-deploy disabled, health check `/api/v1/ready`. Its latest listed deploy is live. The current service has the expected environment-variable **names** for app secret, database, Redis, Telegram, Google and storage configuration. Values were not read. Linked environment-group variables are not included in the key-name listing.
- `wanger-architect-public-preview`: public static site, latest deploy succeeded on 2026-12-24. No service environment-variable keys are configured.
- `Wanger-sec`: separate public web service in Oregon, Free plan, one instance. Latest listed deploy is live. Four environment-variable names exist; values were not read.
- `wanger-architect-staging-db`: PostgreSQL 18, Frankfurt, Free plan, status available, primary database, no connection pool, no read replicas, high availability disabled. Render reports that this free database expires on **2027-01-22 12:11 UTC** unless upgraded or replaced. Disk autoscaling is disabled.
- `wanger-architect-staging-kv`: Key Value 8.1.13, Frankfurt, Free plan, available. Persistence mode is **off** and eviction policy is `allkeys_lru`. Treat it as disposable cache/session acceleration only, never as durable queue or source-of-truth storage.
- No Render background worker, cron job or Workflow was found in the workspace inventory. The durable worker/scheduler code is therefore not deployed as a separate Render process here.

### Network and access observations

- The staging API and static preview allow public ingress (`0.0.0.0/0)); this is expected for a public website/API but means application-level authentication, authorization, rate limiting and abuse controls must be tested on the live staging host.
- The Postgres and Key Value resources report empty IP allowlists. Render explicitly rejected the read-only external SQL inspection because the Postgres allowlist blocks all external connections. This is a positive network-restriction signal; it is **not** evidence that database roles or row-level security are correct.
- No Render workspace-member/role inventory action is exposed through the connected read-only tools. Actual member roles, deploy credentials and environment-group membership remain unverified.
- Environment-variable names are visible, but their values and linked environment-group variables are intentionally not inspected. Presence of a key name does not prove its value is valid, rotated or correctly scoped.

### Runtime observations

- Latest listed staging API deployment is live from 2026-12-23 22:04 UTC and its deploy event reports success. Several earlier deploy attempts on 2026-12-23 ended with non-zero exit; the latest listed deployment succeeded.
- Latest static preview deployment succeeded on 2026-12-24 07:49 UTC.
- The 24-hour Render metrics query returned no API HTTP request-count or latency samples and no CPU samples. It returned only three hourly API memory samples (approximately 221–233 MB). These sparse metrics cannot establish performance under load.
- Postgres active connections ranged from 0 to 1 in the available hourly samples; this reflects low observed activity, not load-test evidence.
- A bounded sample of 500 staging API application log records from the 24-hour window was checked in-memory for common bearer-token, Telegram bot-token, secret-assignment, private-key and JWT patterns. No matches were found in that sample. Additional records remained; this is not a complete log-leak certification, and no raw log content was copied into this report.

### Provider audit conclusions

1. **High — Staging database expiry:** plan a migration/replacement before 2027-01-22 12:11 UTC. This is an availability and recovery risk. No upgrade or replacement was made.
2. **High — No durable deployed worker:** queue/worker/scheduler code from Phase 25 is not represented by a Render background worker or workflow in this workspace inventory. Durable asynchronous production processing is not operationally proven.
3. **High — No verified provider backup/restore:** the live Postgres inventory shows no high availability and no read replicas; no actual off-provider backup or restore was performed or verified in this audit.
4. **Medium — Ephemeral Key Value:** persistence is disabled and eviction is allkeys_lru. Any required durable state must remain in PostgreSQL/object storage.
5. **Medium — Access inventory incomplete:** team member roles, environment groups and deploy credentials could not be inspected with available read-only actions.
6. **Medium — Insufficient runtime evidence:** missing HTTP latency/request and CPU samples mean the current metrics cannot support a stability or capacity conclusion.
7. **Low/observational — Database is externally closed:** empty IP allowlist blocked external SQL inspection. Do not open it broadly for convenience; any temporary narrow allowlist for a specific audit client would require a separately approved change and must be removed immediately afterward.

No penetration test, load test, provider backup restore, secret rotation, role modification, deployment, database mutation or allowlist change was performed.
