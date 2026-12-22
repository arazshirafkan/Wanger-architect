# Phase 5 — Document and File Management

Status: implementation and automated verification complete on Draft PR #24. Real S3-compatible provider and staging acceptance are not complete.

## Implemented in this branch

- Owner-scoped file metadata with optional project association.
- PDF, JPEG, PNG and WebP uploads only; signature-based format detection and content-type agreement.
- 20 MiB per-file and 100 MiB per-account storage limits, extension/signature validation and sanitized display filename, SHA-256 digest and generated opaque storage key.
- Download and delete routes always scope records by authenticated owner; cross-account access returns 404.
- Private/no-store download responses and nosniff header.
- Storage abstraction with local development storage and an S3-compatible adapter using HTTPS endpoint and server-side credentials.
- Local storage is explicitly rejected at runtime outside development; staging/production must configure S3-compatible storage.
- File metadata migration 0009_stored_files, owner/project indexes and database constraints.
- Audit events for upload and deletion.
- Account deletion removes object bytes before account metadata is removed; storage failure fails closed so deletion can be retried.
- Bilingual Documents & Files workspace with upload, list, download and delete actions.

## Security and integrity

- File bytes are never stored in PostgreSQL.
- Clients cannot supply owner IDs or storage keys.
- Project association is checked against the authenticated owner; archived projects reject new files.
- Uploads are read with a strict MAX_FILE_BYTES + 1 bound before storage.
- Download does not expose a public object URL.
- Object storage credentials remain server-side.
- Storage keys are random UUID-based and do not include user-controlled filenames.
- Account deletion does not silently leave object bytes behind; storage errors abort the deletion path.

## Supported scope

- PDF and common raster images: PDF, JPEG, PNG, WebP.
- One-file upload up to 20 MiB.
- User-owned library and optional project association.
- No DWG, DXF, IFC, RVT, archive extraction, preview rendering, OCR, virus scanning or collaborative sharing is claimed.

## Verification

- Added API tests for valid upload/download/delete, invalid signature, cross-account isolation and account-deletion object purge.
- Verified exact head: 7a5529c9ed49d1fa304d869aca7f8a484bf20acd.\n- Backend: 151 pytest tests passed (3 upstream warnings); Ruff passed; mypy passed across 46 source files.\n- Alembic upgrade passed; Docker build and runtime migration smoke test passed; Alembic head is 0009_stored_files.\n- Frontend dependency audit, TypeScript, Vite build, security-header verification and Pages Proxy tests passed.\n- Playwright: 11 E2E tests passed.\n- Dependency audit workflow passed.\n- CI: https://github.com/arazshirafkan/wanger-architect/actions/runs/50982693007\n- Dependency audit: https://github.com/arazshirafkan/wanger-architect/actions/runs/50982693311
- Automated tests do not prove live S3 compatibility, provider durability, backup/restore or staging authorization.

## Remaining acceptance gates

- Run the complete CI suite and fix all failures.
- Provision an approved no-cost/no-card S3-compatible bucket and enter credentials only in the provider secret manager.
- Verify upload/download/delete against the actual provider, including a failed-delete retry and account deletion.
- Verify lifecycle/retention, bucket access policy, encryption-at-rest behavior, backups and cost limits.
- Verify file ownership across two real Google accounts and project association in staging.
- Verify upload UX and accessibility on mobile and Telegram Mini App.

No provider resource, secret, paid plan, deployment or production data was configured by this branch.
