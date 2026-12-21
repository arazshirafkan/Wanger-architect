# Database Design

Status: logical target schema only; no tables are implemented. Schema changes use Alembic migrations only.

## Conventions
PostgreSQL, UUID primary keys, UTC timestamptz, created_at/updated_at, Telegram IDs BIGINT. No file bytes in PostgreSQL. User-owned repository methods require internal owner ID.

## Identity
users: internal Wanger UUID, preferences, account status, tier, timestamps.
auth_identities: provider, external_id, user_id, created_at, verified_at; unique provider/external_id. Google OIDC sub is mandatory primary external identity. Telegram is linked after proof of control. Email and username are mutable profile data, not identity keys.
sessions: secure opaque/revocable session identifier or token hash, user_id, created/expiry/revocation timestamps and minimal channel metadata. Exact implementation follows security review.

## Feature data
Later phases add activity events (type/time only), append-only audit events, AI threads/usage, projects/notes/tasks and document metadata (owner, optional project, display name, type, size, checksum, random storage key, status, timestamps).

## Reliable deletion
Recommended lifecycle: active → pending_deletion → deleted.
1. Transaction marks document pending_deletion and writes durable outbox/job.
2. Worker attempts idempotent object deletion.
3. Already-absent object may count as success where provider semantics permit.
4. Transient errors retain pending state and retry with bounded backoff.
5. Permanent/repeated failures retain metadata, expose operational status, alert/escalate and enable documented manual recovery.
6. Final metadata cleanup occurs only after confirmed object absence, subject to retention/audit policy.
Never delete the only record identifying the storage object before deletion is confirmed. Track attempts, last safe error category, retry time and completion time. Define abandoned-job detection and recovery before Phase 8 acceptance.

## Audit and account deletion
Audit is append-only through normal app operations. Minimize PII. Classify records as delete, anonymize or retain under documented legal/security basis and retention window. Keep audit integrity while anonymizing identity references where appropriate. No promise of total deletion if retention is required; exact periods require jurisdiction/legal review.

Test empty-to-head migrations, constraints, identity conflicts, deletion state transitions, retry/idempotency and account deletion.
