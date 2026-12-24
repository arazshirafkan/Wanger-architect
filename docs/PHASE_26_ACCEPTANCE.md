# Phase 26 — Security and Final Audit Acceptance

**Status: source-level audit and CI hardening in progress. This phase is not accepted until the live and owner-controlled gates below have evidence.**

Review baseline: `security/phase-26-final-audit`, based on Phase 25 head `f8b3f1c3dbe3dd236cf2f71df00e8bdba8b19d4f`. Review date: 2026-12-24.

## Security audit

- [x] Review repository security architecture, authentication, sessions, authorization, logging, AI consent, file handling, audit events and deletion behavior.
- [x] Review CI security controls: CodeQL, Gitleaks full-history scan, Trivy image scan configuration, pip-audit and npm audit.
- [x] Review security headers and CSP policy mode.
- [x] Record known residual risks and evidence limits in `docs/PHASE_26_SECURITY_AUDIT.md`.
- [ ] Independent human security review of the final diff and deployment configuration.
- [ ] Verify secret values, environment-group variables and provider permissions directly in each provider console. (Names-only inventory completed; values/roles intentionally not inspected.)

## Authorized penetration testing

- [x] Define a safe, staging-only test scope and stop conditions.
- [ ] Confirm an active, owner-approved HTTPS staging origin and exact host scope.
- [ ] Run authenticated and unauthenticated black-box tests against the approved staging target.
- [ ] Test cross-account and cross-resource authorization with two synthetic test accounts.
- [ ] Test session refresh/replay/revocation, CSRF, CORS, webhook authentication, rate limiting and upload/download boundaries.
- [ ] Record findings, severity, reproduction evidence with synthetic data, remediation and retest results.

No production host, third-party target, destructive payload, denial-of-service test, credential stuffing or real-user data is in scope.

## Load and stability

- [x] Review the existing bounded k6 test and its HTTPS/staging hostname/typed-confirmation guard.
- [x] Review CI's isolated local API simulation and smoke-load test design.
- [x] Inspect Render service health/deploy inventory and 24-hour metrics. API request/latency/CPU series were empty and memory had only three samples; this is insufficient for a load conclusion.
- [ ] Run the approved bounded k6 test against live staging after checking provider quotas and service health.
- [ ] Record p50/p95/p99 latency, error rate, CPU, memory, DB pool saturation, queue depth and oldest-job age.
- [ ] Exercise restart/recovery and multi-worker behavior in staging.
- [ ] Define alert thresholds and verify delivery to a private receiver.

## Information-leak review

- [x] Review secret-handling and redacted logging policy.
- [x] Confirm full-history Gitleaks is configured and passed on the Phase 25 baseline commit.
- [x] Confirm request logs are designed to omit query strings and request bodies.
- [ ] Verify frontend bundles, source maps, error responses and artifacts contain no credentials or private user data.
- [x] Sample 500 staging API application log records in-memory for common credential patterns; zero matches. (Additional records remained; this is sampling only.)
- [ ] Verify CSP in Report-Only reports on the real browser origin, then approve enforcement separately.
- [ ] Review backup artifact access and ensure encryption keys/passphrases are stored separately.

## Access review

- [x] Review server-side Google-sub admin allowlist, owner-scoped resource policy, opaque token hashing, refresh rotation and CSRF controls in source.
- [x] Record known limitations: operator/database privilege separation and full operational admin policy are not implemented.
- [ ] Export and review actual provider members, roles, deploy tokens, GitHub app permissions and database roles. (Render member/role inventory is not exposed by available read-only actions.)
- [x] Inventory Render services, Postgres and Key Value resources read-only; confirmed the staging Postgres expires 2027-01-22 and Key Value persistence is off.
- [ ] Remove unnecessary privileges and verify least privilege.
- [ ] Verify account/session revocation and cross-user isolation on live staging.

## Backup recovery

- [x] Review encrypted PostgreSQL backup, SHA-256 integrity and guarded isolated restore scripts.
- [x] Review CI restore test design against disposable synthetic data.
- [ ] Run a provider-to-provider restore from an actual encrypted staging backup into a separate empty staging database.
- [ ] Verify migration head, representative synthetic records, object references and application readiness.
- [ ] Record measured RPO/RTO and retain redacted evidence.

A successful CI restore does not establish a provider backup, off-site retention or disaster recovery.

## Dependency audit

- [x] Review dependency-audit workflow and its pinned/declared scope.
- [x] Dependency audit workflow passed on Phase 25 baseline commit.
- [x] CodeQL and full-history secret scan passed on Phase 25 baseline commit.
- [ ] Confirm the latest Phase 26 head passes the full CI workflow, including Trivy, mypy, backend tests, frontend audit and E2E.

## Final stability gate

- [ ] No unresolved critical/high findings.
- [ ] All high-risk findings have verified fixes and retest evidence.
- [ ] Live staging auth, upload, download, worker, backup and alert paths pass.
- [ ] Rollback and incident response are rehearsed.
- [ ] Owner accepts the final report and approves any production release separately.

## Owner-controlled blockers

The following actions must not be performed without the owner's explicit approval and the actual provider access/scope: paid resources, provider role changes, secret rotation, production deploys, production data changes, external penetration tests against a public target, or load tests that may consume provider quotas.

## Acceptance rule

Phase 26 is **not complete** while any live test, penetration test, access review, provider restore, or critical/high remediation remains unchecked. Source review and automated scans are useful evidence, not a penetration-test certificate or production security guarantee.


## Render inventory facts requiring owner planning

- Staging Postgres free instance expires 2027-01-22 12:11 UTC; choose an upgrade/replacement and migration window before then.
- Staging Key Value has persistence off and must remain non-authoritative cache only.
- No separate Render worker, cron job or Workflow was found; queue consumers are not deployed here.
- Postgres IP allowlist is empty and blocks external SQL access. Do not broaden it without a narrowly scoped, temporary, approved audit need.
