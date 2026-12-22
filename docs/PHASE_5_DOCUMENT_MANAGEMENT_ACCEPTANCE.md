# Phase 5 — Document Management Acceptance

## Automated acceptance

- [ ] Migration from 0008_projects creates stored_files, constraints and indexes.
- [ ] PDF/JPEG/PNG/WebP valid signatures and matching content types are accepted.
- [ ] Invalid signatures, mismatched MIME, empty files and unsupported formats are rejected.
- [ ] Files above 20 MiB are rejected before object storage.
- [ ] User A cannot list, download or delete User B's file.
- [ ] Project association is validated against the authenticated owner.
- [ ] Archived projects reject new file uploads.
- [ ] Download responses are private/no-store and nosniff.
- [ ] Storage failure does not create metadata for an incomplete upload.
- [ ] Delete removes object bytes before metadata.
- [ ] Account deletion removes all owned object bytes and metadata; storage failure aborts deletion.
- [ ] Existing authentication, project, AI, calculation and browser suites remain green.

## Manual staging acceptance

- [ ] Configure a no-cost/no-card S3-compatible provider with private bucket policy.
- [ ] Configure FILE_STORAGE_BACKEND=s3 and credentials in the backend secret manager only.
- [ ] Upload and download each supported type through the actual provider.
- [ ] Verify file size boundary and malformed/mismatched content rejection.
- [ ] Verify two-account isolation for list, download and delete.
- [ ] Associate a file with an owned project; reject another user's project ID.
- [ ] Delete a file and confirm the provider object is gone.
- [ ] Simulate storage outage during deletion and verify metadata/account deletion is not falsely reported complete.
- [ ] Verify account deletion removes object bytes.
- [ ] Verify provider lifecycle, backup/restore, encryption and cost controls.
- [ ] Review mobile and Telegram Mini App UX/accessibility.

## Explicitly out of scope

DWG, DXF, IFC, RVT, CAD/BIM parsing, OCR, antivirus scanning, archive extraction, public sharing links, team collaboration, version history, thumbnails and document preview.
