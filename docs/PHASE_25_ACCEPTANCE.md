# Phase 25 — Cloud Infrastructure Acceptance

This checklist distinguishes code/CI evidence from live provider acceptance. A checked source item never implies a live deployment.

## Server deployment
- [x] Staging API service is deployed on Render Free Frankfurt.
- [x] API deployment auto-deploy is disabled.
- [x] Provider logs show repeated HTTP 200 from the readiness endpoint.
- [ ] Independently verify TLS, liveness, readiness and representative authenticated/unauthenticated routes.
- [ ] Deploy the same immutable image digest separately as API, bot and worker processes.
- [ ] Verify graceful shutdown, restart and rollback for each process.

## Storage
- [x] Storage adapter boundary exists in application source.
- [x] Encrypted PostgreSQL backup/restore scripts exist and are exercised in disposable CI.
- [ ] Select and provision approved private durable object storage.
- [ ] Verify upload size/type/checksum, private access, short-lived signed URLs and idempotent deletion.
- [ ] Verify object deletion retry/reconciliation after account deletion.
- [ ] Confirm database and object-store retention/deletion policies align.

## Independent workers and parallel processing
- [x] Implement PostgreSQL durable job table and transactional outbox foundation (migration 0016; enqueue API is transaction-scoped).
- [x] Implement atomic job claiming with SKIP LOCKED, lease expiry and safe reclaim after worker crash.
- [x] Implement bounded concurrency, per-job timeout, exponential retry delay and dead-letter state.
- [x] Implement unique idempotency keys; [ ] task-specific owner authorization/context checks remain required as domain handlers are added.
- [x] Add independent worker and scheduler CLI entrypoints; [ ] provider deployment/service definition remains pending.
- [x] Add graceful SIGINT/SIGTERM shutdown; [ ] provider-level worker liveness/readiness remains pending.
- [ ] Prove two or more deployed workers can process independent jobs without duplicate side effects.
- [x] Implement expired-lease reclaim and terminal dead-letter state; [ ] execute provider-level crash/restart acceptance.

## Distributed queue
- [x] Decision recorded: PostgreSQL is the durable source of truth; current Redis is not a durable queue.
- [x] Implement queue schema and claim/owner indexes; [ ] add retention/operational inspection and production outbox integration.
- [x] Add PostgreSQL integration tests for idempotent enqueue and lease ownership; [ ] run CI and extend crash/lease-expiry/poison-job integration coverage.
- [ ] Ensure queue depth, oldest-job age, retry count and dead-letter count are observable.
- [ ] Only introduce a dedicated broker after measured need and explicit cost/provider approval.

## Monitoring
- [x] Liveness/readiness endpoints and synthetic-monitor source exist.
- [x] Alert payload design excludes user content, tokens and request bodies.
- [ ] Configure the real staging base URL and a private alert receiver.
- [ ] Verify scheduled probes and a real alert delivery.
- [ ] Add worker queue depth/age, failed jobs, process restarts, DB pool saturation, storage errors and latency signals.
- [ ] Define incident owner, severity, escalation and alert deduplication policy.

## Disaster recovery
- [x] Encrypted backup, SHA-256 integrity verification and guarded isolated restore helpers exist.
- [x] CI restores an encrypted backup into a separate disposable PostgreSQL database.
- [ ] Choose an external encrypted backup destination and retention schedule.
- [ ] Complete an actual staging provider-to-provider restore into a separate empty target.
- [ ] Verify representative records, object references, migration head and application readiness after restore.
- [ ] Record measured RPO/RTO and recovery owner.
- [ ] Exercise restore and document recovery of pending object-deletion jobs.

## Scalability
- [x] Dockerized API and bounded local k6 simulation exist.
- [x] Manual staging load test is limited to five VUs / 120 seconds and requires typed confirmation.
- [ ] Run the guarded load test against actual staging after checking provider quotas.
- [ ] Record p50/p95/p99 latency, error rate, CPU, memory, DB pool usage and queue age.
- [ ] Establish measured scale thresholds and independent API/worker replica policy.
- [ ] Verify database connection budgeting and backpressure under saturation.
- [ ] Verify horizontal scale does not break scheduled work, webhook idempotency or job ownership.

## Explicit owner approvals required
- [ ] Choose/approve durable object-storage provider and its billing/account terms.
- [ ] Approve any paid or card-backed resource, database upgrade or durable broker.
- [ ] Approve changes to provider IP allowlists, secrets, domains or production credentials.
- [ ] Approve production deployment and production data migration separately.

## Acceptance rule

Phase 25 remains **blocked / not accepted** until every required implementation and live staging item is evidenced. Production is not implied by Phase 25 acceptance. Never accept real user data on the current temporary staging stores.
