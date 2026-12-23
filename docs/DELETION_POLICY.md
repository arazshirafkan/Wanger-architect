# Wanger Architect — Data Deletion Contract

Status: architecture and retention contract. Project, AI-conversation and document deletion workflows are implemented in the current Draft branch stack; external object deletion remains asynchronous and operationally unaccepted.

## Current account and resource deletion coverage

The current account-deletion operation:
- Requires an authenticated Wanger session and exact confirmation.
- Revokes access sessions and refresh-token families.
- Removes Google and Telegram identity links.
- Clears email and display name.
- Resets role and marks the account deleted.
- Anonymizes existing audit actor/target references while preserving the minimal event history.

Later Draft phases add owner-scoped project deletion, AI conversation deletion/retention, and durable document/object-storage deletion. Document records remain queued until the storage adapter confirms deletion; account deletion anonymizes and queues undeleted file records. These code paths are not evidence of live provider cleanup, backup expiry, or complete legal erasure.

## Required deletion model for future modules

Use a durable deletion-job table with:
- UUID job ID and idempotency key.
- Resource type and internal resource ID.
- Requesting account ID where retention is permitted.
- State: pending, processing, retry_wait, completed, permanently_failed.
- Attempt count, next_attempt_at, created_at, completed_at.
- Sanitized last error code; never store secrets or file contents.
- Minimal tombstone metadata needed to prevent resurrection and reconcile retries.

## Processing contract

1. Authorize ownership and validate the deletion request.
2. In one database transaction, mark the resource as deletion-pending, prevent further reads/writes, and enqueue the durable job.
3. Worker claims jobs with concurrency-safe locking and a bounded lease.
4. Delete object-storage objects idempotently. Treat an already-missing object as successful deletion.
5. Delete or anonymize dependent database rows according to the resource's retention classification.
6. Mark the job complete only after required external deletion is confirmed.
7. Retry transient errors with exponential backoff and jitter.
8. Escalate permanent failures and stale jobs to restricted operators.
9. Keep only the minimum tracking metadata needed until completion; then apply the documented tombstone/retention policy.

## Account deletion orchestration

Account deletion orchestration must:
- Revoke all sessions and linked identities immediately.
- Prevent new resource creation and access.
- Enqueue deletion for all owned projects, AI threads, documents and stored objects.
- Ensure child resources are included even when parent relationships are incomplete.
- Be safe to retry after partial completion.
- Report completion only when all in-scope jobs have completed or a clearly disclosed legal-retention exception applies.

## Storage requirements

- Random object keys; never derive object keys from email or other PII.
- Store object keys and deletion state in the database, not file bytes.
- Do not delete tracking rows before object deletion is confirmed.
- Never expose permanent storage credentials to the browser or Telegram client.
- Use narrowly scoped server-side storage credentials.
- Monitor pending age, retries and permanent failures.

## Retention and backups

Define separate retention schedules for live records, audit events, logs, backups and legally retained records. Backup expiry may lag live deletion; disclose this accurately. Access to retained backups must be restricted and restoration procedures must reapply deletion tombstones before serving traffic.

## Acceptance tests

- Repeated deletion request is idempotent.
- Worker crash after storage deletion but before DB acknowledgement is recoverable.
- Missing object is treated as deleted.
- Transient storage outage retries without losing the job.
- Permanent failure is visible to restricted operators without leaking object contents.
- Account deletion prevents login immediately even while background deletion is pending.
- No child resource remains accessible after parent deletion begins.
