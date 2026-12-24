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
- [ ] Implement PostgreSQL durable job table and transactional outbox.
- [ ] Implement atomic job claiming, lease renewal/expiry and safe reclaim after worker crash.
- [ ] Implement bounded concurrency, task timeout, retry/backoff/jitter and dead-letter state.
- [ ] Implement idempotency keys and per-owner authorization/context checks.
- [ ] Add a worker CLI/entrypoint and independent deployment/service definition.
- [ ] Add worker liveness/readiness and graceful shutdown.
- [ ] Prove two or more workers can process independent jobs without duplicate side effects.
- [ ] Prove crash/restart recovers leased jobs and exhausted jobs become inspectable terminal failures.

## Distributed queue
- [x] Decision recorded: PostgreSQL is the durable source of truth; current Redis is not a durable queue.
- [ ] Implement and test queue/outbox schema, indexes, retention and operational inspection.
- [ ] Test enqueue transaction rollback, duplicate delivery, worker crash, lease expiry and poison-job handling.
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
