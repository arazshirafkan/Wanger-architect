# Phase 5 — Documents and Files Progress

Status: document/file lifecycle implementation and quota-accounting correction are integrated into `main` through the consolidated Phase A integration (PR #28). Historical exact-head CI evidence for the original PR chain is retained below. Live object-storage acceptance remains pending.

## Implemented in code
- Owner-scoped listing, upload and download routes.
- PDF, JPEG, PNG and WebP signature checks; declared MIME type must match detected content.
- 20 MiB per-file limit and 200 MiB per-account quota; active, pending_deletion and deletion_failed rows count until storage deletion succeeds, serialized per account with a PostgreSQL advisory transaction lock.
- Safe leaf-name normalization, SHA-256 metadata, random per-file object keys and project association.
- Local storage restricted to development and an HTTPS S3-compatible adapter for non-local environments.
- Private/no-store downloads with nosniff.
- Durable deletion queue stored in file metadata, bounded retries, exponential backoff, failure state, operator requeue and minimal tombstones.
- Account deletion anonymizes file ownership and queues all non-deleted objects. Project deletion cannot cascade away deletion records.
- Migration 0009 creates file metadata; migration 0010 adds deletion lifecycle and nullable owner/project references.

## Automated verification status
Exact-head CI run [#336](https://github.com/arazshirafkan/wanger-architect/actions/runs/50985047043) and dependency audit [#335](https://github.com/arazshirafkan/wanger-architect/actions/runs/50985047024) passed on PR #25:
- Ruff, mypy, Alembic upgrade, **163 pytest tests**, Docker build and image smoke check.
- Frontend dependency audit, TypeScript, Vite production build, security-header verification, **8 Pages Proxy tests** and **11 Playwright E2E tests**.
- `pip-audit` dependency audit passed.
- Pytest reported three existing Starlette/HTTPX deprecation warnings in unrelated tests; no test failures.

## Manual / operational gates
- Configure S3-compatible credentials and FILE_MAINTENANCE_SECRET in an isolated staging secret manager.
- Verify upload, download, delete, retry and account deletion against the actual selected storage provider.
- The S3 adapter verifies object absence after deletion and fails closed for versioned/suspended buckets; verify the selected provider's versioning and retention behavior in staging.
- Provision a scheduler to invoke POST /api/v1/files/maintenance/deletions and verify alert delivery from the returned failed count.
- Test quota behavior with concurrent uploads and verify that queued/failed deletions continue consuming quota until object deletion succeeds. PR #26 exact-head CI run #343 passed the regression suite (167 backend tests); dependency audit run #342 also passed.
- EXIF stripping and malware scanning are not implemented.
- No production storage, paid resource, scheduler or deployment has been provisioned.

## Exit gate
The source implementation is integrated into `main`; the original PR-chain merge gate is historical. Operational acceptance remains open until real isolated staging proves ownership isolation, quota enforcement, object deletion, retries, account deletion, scheduler execution and alert delivery against the selected durable storage provider.
