# Phase 25 — Cloud Infrastructure Progress

**Status: infrastructure foundation documented; staging API exists and is readiness-healthy in provider logs; Phase 25 is NOT complete.** This phase is intentionally split between source-level work that can be reviewed safely and provider operations that require explicit owner approval.

## Scope and evidence (24 December 2026)

| Area | Current evidence | Status |
|---|---|---|
| Server deployment | Render Free Frankfurt API service exists; auto-deploy is disabled; deployment is reported Live and provider logs show repeated HTTP 200 from `/api/v1/ready`. | Staging only |
| Storage | PostgreSQL is the intended source of truth; current staging PostgreSQL is temporary Free infrastructure. Document storage adapter exists, but durable object storage is not provisioned. | Partial |
| Independent Workers | API, Telegram bot, document processing and maintenance concerns exist in source, but no independently deployed worker service/process with its own lifecycle and health contract is evidenced. | Not complete |
| Parallel processing | CI exercises isolated API/database/cache services; no production-safe worker concurrency, bounded execution pool or cross-process coordination acceptance is evidenced. | Not complete |
| Distributed queue | Redis is currently a transient cache/control plane; current staging Key Value has persistence disabled. It is not an acceptable durable job queue. | Not complete |
| Monitoring | Synthetic monitor, health/readiness endpoints and privacy-minimized alert hooks exist in source. The scheduled monitor skips without a configured staging URL and alert route. | Source complete; live wiring pending |
| Disaster recovery | Encrypted PostgreSQL backup/restore scripts and isolated CI restore test exist. No external encrypted backup retention or provider-to-provider restore has been executed. | Source/CI complete; live DR pending |
| Scalability | Containerized API, health checks, bounded k6 workflow and stateless-service direction exist. No real staging load test or autoscaling/capacity evidence exists. | Foundation only |

## Target topology

Keep the initial deployment a modular monolith with independently runnable processes, not a premature microservice fleet:

- **Web/API service:** stateless FastAPI HTTP process; serves browser and Telegram same-origin gateway traffic.
- **Bot service:** separate process and deployment lifecycle; Telegram polling/webhook mode must be explicitly selected per environment, never both.
- **Worker service:** one or more replicas running the same versioned application image with a worker entrypoint. Workers claim durable jobs, enforce bounded concurrency, apply timeouts, retry transient failures with exponential backoff and jitter, and move exhausted jobs to a dead-letter state.
- **Scheduler:** a single elected/lease-protected scheduler or external scheduler that only enqueues idempotent jobs. It must not perform long-running document/AI work inside the API process.
- **PostgreSQL:** authoritative records, job state, transactional outbox, ownership and audit trail.
- **Redis:** disposable coordination only (rate limits, short-lived locks, cache and provider webhook deduplication). Never the sole copy of a queued job or user document.
- **Object storage:** private S3-compatible bucket with server-side encryption, least-privilege credentials, lifecycle policy and durable deletion workflow. Never use Render local disk for user documents.
- **Monitoring:** external synthetic probes plus provider metrics/logs; alerts carry request/job IDs and minimal operational metadata, never tokens, user content or document contents.

### Queue decision

Use PostgreSQL-backed durable jobs and a transactional outbox as the first queue implementation. This avoids treating the current non-persistent Redis instance as durable infrastructure and avoids introducing another paid dependency. Use row locking with `FOR UPDATE SKIP LOCKED`, lease expiry, attempt counters, idempotency keys and explicit terminal/dead-letter states. Redis may later accelerate wake-ups, but PostgreSQL remains the source of truth. A move to a dedicated broker (for example a managed durable queue) requires measured throughput need, failure semantics, cost review and owner approval.

### Storage decision

Keep database metadata separate from binary objects. The storage adapter must support private object keys, streaming upload/download, content-type and size validation, checksum metadata, signed short-lived access, and idempotent deletion. Local storage is development-only; ephemeral staging disk is synthetic-test-only. Do not select or activate a cloud bucket until its no-card/price/retention terms and account checkout behavior have been verified and approved.

## Safety and rollout rules

- No production deployment, paid resource, payment method, auto-upgrade, production credential change, public AI enablement or production data migration is authorized by this phase request.
- Do not use the unrelated Wanger Security service or another Wanger bot's runtime as shared infrastructure.
- Do not change database IP allowlists or provider secrets without an explicitly scoped owner action.
- Do not accept real user documents or invite real users while staging databases are temporary, Redis is non-persistent, object storage is absent and external recovery is untested.
- Deploy API, bot and workers from the same immutable commit/image digest; use backward-compatible migrations and stop workers before incompatible schema changes.
- Scale API and workers independently. Worker concurrency must be bounded by database pool size, memory, CPU and provider quotas.
- All background jobs must be idempotent, owner-scoped and safe to retry. Deletion jobs must remain retryable and auditable.

## Implementation progress

The first durable queue/worker slice is now implemented on the Phase 25 branch:

- PostgreSQL `background_jobs` table with JSONB payload, idempotency key, retry counters, lease ownership/expiry, terminal dead-letter state and claim/owner indexes.
- Atomic enqueue with `ON CONFLICT DO NOTHING`; it does not roll back the caller's transaction.
- Atomic multi-worker claim uses `FOR UPDATE SKIP LOCKED`; completion/failure requires the current worker lease owner.
- Bounded worker process (`wanger-worker`) with graceful SIGINT/SIGTERM stop, allow-listed handlers, per-job timeout, exponential retry delay and dead-lettering.
- Independent scheduler process (`wanger-scheduler`) enqueues hourly expired-AI-conversation cleanup with an idempotency key. The handler deletes expired conversation rows and relies on the existing message cascade.
- CI migration round-trip automatically covers the new schema; PostgreSQL integration tests cover idempotent enqueue and worker-owned claim/completion.

This is a working infrastructure foundation, not yet full task migration: document/OCR/AI work has not been routed through the queue, there is no provider-deployed worker/scheduler process, and the current staging database is temporary. Do not deploy the worker against staging until the new migration is applied and the service command/environment are reviewed.

## Work remaining

The source-level design and first queue slice are now in place. Implementation and operational acceptance still require:
1. Implement and test a durable PostgreSQL job/outbox subsystem and worker entrypoint; wire each long-running task to it.
2. Add independent API, bot and worker service definitions with separate health/readiness checks and graceful shutdown.
3. Provision and test private durable object storage.
4. Configure external encrypted backup retention and complete an isolated provider-to-provider restore.
5. Configure the staging monitor URL and alert receiver; verify a real alert arrives.
6. Run the guarded k6 workflow against the actual staging API and record latency, error rate and provider quotas.
7. Verify external TLS, proxy, auth/session, upload/download and worker recovery behavior from an independent client.
8. Replace expiring Free database and non-persistent cache before any real-user data is accepted.

## Phase gate

This progress record does not claim that a design document is a running worker, that a CI restore is a live disaster-recovery test, or that a Live provider status is production readiness. Phase 25 can be accepted only when the technical implementation and live staging evidence above are complete. Production remains a separate approval gate.
