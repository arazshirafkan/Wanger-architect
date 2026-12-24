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

### F26-08 — Deployment inventory documentation is inconsistent
**Severity:** Medium.  
**Evidence:** Phase 25 acceptance/progress material describes a Render staging API as deployed, while the infrastructure operations inventory says no Wanger Architect API service or Cloudflare Pages project exists.  
**Impact:** Operators could make decisions against a stale or contradictory environment inventory.  
**Required remediation:** Reconcile the actual provider inventory and update one authoritative runbook before deploying, running penetration tests or restoring backups.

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
