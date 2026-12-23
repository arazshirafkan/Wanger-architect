# Database Design

PostgreSQL, UUID primary keys, UTC timestamptz, Telegram IDs stored as strings to preserve exact identity representation. No file bytes in PostgreSQL. User-owned repository methods require internal owner ID. Schema changes use Alembic migrations only.

## Identity schema (Phase 2)

- `users`: internal Wanger UUID, mutable profile email/display name, preferences, status, role and timestamps.
- `auth_identities`: provider, external_id, user_id, created_at, verified_at. Unique provider/external_id prevents one external identity mapping to multiple accounts. Unique provider/user_id limits each Wanger account to one identity per provider. Google OIDC `sub` is mandatory identity key; Telegram is a linked channel identity. Email is never an identity key.
- `user_sessions`: short-lived access session; user_id, SHA-256 token hash, channel, created/expiry/revocation/last-used timestamps. Raw access tokens are never persisted.
- `refresh_tokens`: user_id, family UUID, SHA-256 token hash, channel, created/expiry/used/revoked timestamps. Each token is single-use; replay revokes all tokens in its family. Raw refresh tokens are never persisted.
- `audit_events`: append-only, protected by a PostgreSQL trigger that rejects row deletion and content mutation; actor/target references may only be nulled for account-deletion anonymization. Fields include internal IDs, event type, minimal JSON metadata and timestamp. Never store provider tokens, email, Telegram profile details, messages or file contents in audit metadata.

## Feature data
Later phases add activity events (type/time only), AI threads/usage, projects/notes/tasks and document metadata (owner, optional project, display name, type, size, checksum, random storage key, status, timestamps).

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
Audit rows are protected by a PostgreSQL trigger that rejects DELETE and changes to event content; actor/target references may only be nulled for deletion anonymization. Restricted operator access still requires hardening. Current self-service deletion revokes credentials, removes external identity rows, clears user email/display name, sets status=deleted and anonymizes actor/target references in prior audit events. Minimal audit event types/timestamps remain. This only covers current auth/profile tables. When projects, AI threads or documents are introduced, account deletion must add their DB cleanup and durable object-storage deletion jobs before those features launch. No promise of total deletion if retention is required; exact periods require jurisdiction/legal review.

Test empty-to-head migrations, constraints, identity conflicts, deletion state transitions, retry/idempotency and account deletion.
\n## Document deletion implementation (Phase 5)\n\n`stored_files` is both the document metadata table and the durable deletion queue. Deletion changes `active` to `pending_deletion` in the same transaction as the request/audit event. The row and random object key remain available until the storage adapter's idempotent delete succeeds. Failures store only the exception class, increment an attempt counter and schedule exponential backoff; after ten failures the row becomes `deletion_failed` and remains available for operator recovery. A successful delete changes the row to `deleted`, records completion time, and scrubs the original filename, checksum, owner/project links and storage key. The tombstone remains without object locator or user identity. Project deletion sets `project_id` to null rather than cascading away deletion records. Account deletion anonymizes ownership and queues all non-deleted objects; it does not synchronously delete external bytes.\n\nThe maintenance endpoint processes a bounded batch and returns selected/completed/retried/failed counts. A separately authenticated recovery endpoint requeues failed rows. The endpoint must be invoked by a scheduler or operator; no scheduler is provisioned by this code change. Configure `FILE_MAINTENANCE_SECRET` only in the backend secret manager.\n

## Document deletion implementation (Phase 5)

stored_files is both the document metadata table and the durable deletion queue. Deletion changes active to pending_deletion in the same transaction as the request/audit event. The row and random object key remain available until the storage adapter's idempotent delete succeeds. Failures store only the exception class, increment an attempt counter and schedule exponential backoff; after ten failures the row becomes deletion_failed and remains available for operator recovery. A successful delete changes the row to deleted, records completion time, and scrubs the original filename, checksum, owner/project links and storage key. The minimal tombstone remains without an object locator or user identity. Project deletion sets project_id to null rather than cascading away deletion records. Account deletion anonymizes ownership and queues all non-deleted objects; it does not synchronously delete external bytes.

The maintenance endpoint processes a bounded batch and returns selected/completed/retried/failed counts. A separately authenticated recovery endpoint requeues failed rows. The endpoint must be invoked by a scheduler or operator; no scheduler is provisioned by this code change. Configure FILE_MAINTENANCE_SECRET only in the backend secret manager.


## Calculation history (migration 0011)

The `calculation_records` table stores explicit user-saved calculation snapshots. It contains an owner foreign key to `users` with `ON DELETE CASCADE`, an optional project foreign key with `ON DELETE SET NULL`, tool identifier, title, engine version, normalized input JSONB, result JSONB and creation timestamp. Indexes support owner-ordered history and project-ordered history.

The API always filters reads and deletes by both record ID and authenticated owner ID. A client cannot submit a trusted result snapshot: the backend reruns the deterministic engine and stores that result. Save/delete audit events include only calculation ID, tool ID and optional project ID, never raw inputs or result content. User account deletion cascades through calculation history. Project deletion detaches history rather than deleting the user's calculation records.

## Subscriptions (migration 0015)

`user_subscriptions` stores one current subscription row per Wanger user. It records the plan key, lifecycle status, provider marker, opaque provider subscription reference, current period boundaries, cancel-at-period-end flag and timestamps. The unique user foreign key prevents multiple simultaneous current rows. Provider references are never accepted from the client. The sandbox provider is for explicit non-production tests only. No card data, payment credentials or billing address is stored. Audit events record plan activation and cancellation scheduling without payment secrets or personal billing data.
