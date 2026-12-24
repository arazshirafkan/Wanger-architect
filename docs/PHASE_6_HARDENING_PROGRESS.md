# Phase 6 — Hardening and Release Progress

Status: selected code-level hardening, durable deletion and evidence documents are integrated into `main` through the consolidated Phase A integration (PR #28). Historical PR #25/#26 and exact-head CI evidence is retained below. This phase's source implementation is integrated; operational/security acceptance is not complete and production readiness is not established.

## Implemented in this branch
- Durable file deletion state machine: active → pending_deletion → deleted, with deletion_failed for exhausted retries.
- Database row retained until storage deletion succeeds; bounded batches use SELECT FOR UPDATE SKIP LOCKED and keep row locks through one transaction commit.
- Exponential retry delay capped at 24 hours; ten failures become observable as deletion_failed.
- Operator-only requeue endpoint resets attempts and appends an audit event.
- Account deletion queues and anonymizes all undeleted file records rather than synchronously deleting external objects.
- Successful deletion scrubs filename, checksum, storage key, owner and project associations while retaining a minimal tombstone.
- Maintenance endpoints require constant-time comparison against a distinct FILE_MAINTENANCE_SECRET; staging/production configuration rejects missing/short secrets.
- Per-account storage quota check serialized using a PostgreSQL advisory transaction lock. PR #26 corrects accounting so pending_deletion and deletion_failed records remain charged until successful object deletion.
- Threat model, database/security documentation and release/acceptance checklists added.

## Automated verification
- Regression tests cover successful deletion, retry scheduling, exhausted attempts, operator requeue, owner isolation and account-deletion queueing.
- Exact-head CI run [#334](https://github.com/arazshirafkan/wanger-architect/actions/runs/50984771968) passed Ruff, mypy, Alembic upgrade, 163 pytest tests, Docker build and image smoke check. Frontend and dependency audit passed in the same PR run set. Three existing Starlette/HTTPX deprecation warnings remain; no test failures.

## Not implemented / not verified
- Independent security review or penetration test.
- Live-host configuration review and independent security/penetration testing. Repository-side Gitleaks secret scanning, Trivy container scanning and CodeQL analysis are now configured in CI.
- Load testing and rate-limit tuning under realistic concurrency.
- Accessibility audit and full Persian/English localization review.
- Backup restore drill and monitoring alert delivery.
- Live scheduler provisioning and maintenance endpoint execution.
- Real S3-compatible provider delete/versioning semantics.
- EXIF stripping, malware scanning and orphan-object reconciliation after the rare object-upload/database-commit failure window.
- Legal review of privacy policy, terms, retention periods and jurisdiction-specific deletion obligations.
- Production deployment, webhook change or paid infrastructure.

## Exit gate
The source implementation is integrated into `main`; the old PR-chain merge gate is historical. Operational acceptance remains blocked until staging provider and recovery tests pass, restore/alert drills are evidenced, and independent security/accessibility review closes critical findings. Production still requires separate explicit approval.
