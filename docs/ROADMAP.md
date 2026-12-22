# Wanger Architect — Six-Phase Delivery Roadmap

This is the active delivery roadmap. It supersedes the older exploratory phase numbering in the original product brief. Status distinguishes implementation on unmerged branches from merged and operationally accepted work.

## Phase 1 — Foundation stabilization and integration

**Status: implementation exists across stacked Draft PRs; not complete.**

- FastAPI/PostgreSQL/Redis foundation, Google identity, Telegram linking, device sessions, calculation engine, shared React frontend, Pages proxy and security hardening are present across PRs #2–#19.
- PRs remain stacked and unmerged. Review the dependency chain, reconcile all branch heads, perform an independent code review and merge in order.
- CI passing on a child PR does not mean the complete stack is merged or accepted.

**Exit gate:** reviewed, conflict-free PR chain merged to `main`; main CI green; no unresolved critical security or data-integrity findings.

## Phase 2 — Operational infrastructure and real staging acceptance

**Status: code and runbooks prepared; real staging not provisioned or accepted.**

- Isolated Render staging Blueprint and Cloudflare Pages proxy plan are documented.
- Provider configuration, Google OAuth staging client, Telegram test bot, Neon PostgreSQL and Upstash Redis are not yet live-accepted.
- Browser cookie/CSRF/refresh, Telegram Mini App, backup/restore and monitoring alert delivery still require real staging evidence.

**Exit gate:** approved no-cost resource plan, isolated staging deployed from reviewed `main`, all provider/client acceptance checks recorded, backup restore and alert delivery proven. No production deployment is implied.

## Phase 3 — AI Architect

**Status: code-complete on the integrated candidate; not provider-accepted and intentionally disabled.**

- Provider-independent gateway, consent gates, usage reservations, monthly user/shared spend limits, unknown-outcome reconciliation, private conversations, retention controls and bilingual shared UI are implemented.
- AI remains disabled until provider pricing/tokenizer assumptions and budgets are independently validated.
- Recurring physical expiry cleanup and live provider acceptance remain launch gates.

See `PHASE_3_AI_ARCHITECT_PROGRESS.md` and `PHASE_3_AI_ARCHITECT_ACCEPTANCE.md`.

## Phase 4 — Project management

**Status: implementation and automated verification complete on Draft PR #22; real staging acceptance pending.**

- Owner-scoped project CRUD/listing, lifecycle state, archive/restore, notes and tasks are implemented in the backend.
- Database migration, ownership tests, audit events and account-deletion cleanup are included.
- A bilingual browser/Mini App project workspace supports project creation/editing, notes, tasks, status updates and archive/restore.
- The exact code head passed 149 backend tests, 11 Playwright E2E tests, Ruff, mypy, migration, Docker, frontend build and dependency audit.
- File associations, team collaboration, Gantt scheduling and AI project context remain out of scope.

See `PHASE_4_PROJECT_MANAGEMENT_PROGRESS.md` and `PHASE_4_PROJECT_MANAGEMENT_ACCEPTANCE.md`.

## Phase 5 — Documents and files

**Status: implementation prepared on Draft PR #24; CI and live provider acceptance pending.**

- PDF/JPEG/PNG/WebP upload, download, delete, owner checks, 20 MiB per-file and 100 MiB per-account limits, signature/extension validation, SHA-256 metadata and optional project association.
- Local storage is development-only; S3-compatible storage adapter is available for staging/production.
- File bytes remain outside PostgreSQL. Account deletion removes object bytes before account records are deleted.
- DWG/DXF/IFC/RVT and document parsing are not implemented or claimed.

See `PHASE_5_DOCUMENT_MANAGEMENT_PROGRESS.md` and `PHASE_5_DOCUMENT_MANAGEMENT_ACCEPTANCE.md`.

## Phase 6 — Hardening and release

**Status: not started as a consolidated release gate.**

- Threat model, authorization review, dependency/container checks, load and rate-limit tests, accessibility, localization, backup/restore drills, deletion/retention evidence, migration safety, monitoring and incident/rollback runbooks.
- Privacy/terms, operator controls and final product acceptance.
- Production release only after explicit approval and a separately reviewed deployment plan.

## Global constraints

- Keep the modular monolith; do not introduce microservices without measured need.
- Prefer free/no-card infrastructure. Do not start paid trials, add payment methods, or create paid resources.
- Never paste secrets into chat, issues or pull requests. Enter them only in provider secret managers.
- Do not change production credentials, webhooks, deployments or data without a separate explicit approval.
- Never treat mocked CI as live provider acceptance or engineering/code-compliance certification.
