# Phase 5 — Documents Acceptance Checklist

## Automated
- [ ] Alembic upgrade from empty database through head.
- [ ] Upgrade from the previous release head through 0009 and 0010.
- [ ] Downgrade safety check before any anonymized tombstones exist.
- [ ] Ruff and mypy pass.
- [ ] Upload accepts valid PDF/JPEG/PNG/WebP signatures and rejects mismatched MIME types.
- [ ] File size limit and per-account quota are enforced.
- [ ] Concurrent uploads cannot exceed the quota.
- [ ] List/download/delete reject cross-account access with 404.
- [ ] Deleted/pending files cannot be downloaded or listed as active.
- [ ] Storage failure retains metadata and schedules retry.
- [ ] Ten failed attempts move a row to deletion_failed.
- [ ] Operator requeue resets the retry counter and appends an audit event.
- [ ] Account deletion anonymizes file owner/project links and queues objects.
- [ ] Project deletion does not cascade away pending deletion records.

## Manual staging
- [ ] S3-compatible storage credentials entered only in the provider secret manager.
- [ ] Upload/download/delete verified against the real staging bucket.
- [ ] Bucket versioning, retention and lifecycle settings reviewed.
- [ ] Missing object is treated idempotently; provider errors remain retryable.
- [ ] Scheduled maintenance endpoint invoked with the secret header.
- [ ] A forced provider failure produces retry/failure metrics and an alert.
- [ ] Recovery endpoint requeues a failed deletion and the next run completes it.
- [ ] Account deletion with multiple files completes without losing object locators.
- [ ] No production user data or production credentials used.

## Known exclusions
No EXIF stripping, malware scanning, virus quarantine, document preview, signed public URLs, DXF/DWG/IFC/Revit support or production acceptance is claimed.
