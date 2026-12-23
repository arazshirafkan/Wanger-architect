# Phase 4 — Project Management

Status: implementation slice on Draft PR #22. Backend and frontend code are implemented and automated verification is green on the final code head. Real two-account staging acceptance is still required before the phase is accepted.

## Implemented

- Owner-scoped project create, list, read and update APIs.
- Project lifecycle states: active, paused, completed and archived.
- Soft archive and restore; archived projects are excluded from default lists and reject edits/content creation until restored.
- Project notes: create, list and delete.
- Project tasks: create, list, update status/priority and delete; optional due date is supported by the API.
- Database migration `0008_projects`, status/priority constraints, foreign keys and query indexes.
- Audit events for project, note and task mutations.
- Account deletion explicitly purges owned projects; database cascades remove associated notes and tasks.
- Bilingual browser/Telegram Mini App workspace for creating/editing projects, adding/deleting notes and tasks, changing task status, and archiving/restoring projects.
- Browser E2E coverage for the project workflow and API contracts.

## Security model

Every project lookup includes both the project ID and authenticated owner ID. Child note/task reads and mutations include project ID and owner ID. Cross-account IDs return 404. The API never accepts an owner ID from request bodies. Archived projects are read-only until restored.

## Verification on code head `ac66f326667a1b862dee3e80a5c22586b3e05083`

- Ruff: passed.
- mypy: passed, 41 source files.
- Alembic upgrade to head: passed.
- Backend: 149 pytest tests passed (3 warnings).
- Docker build and runtime migration-file/head smoke test: passed.
- Frontend dependency audit, TypeScript, Vite build, security-header checks and Pages Proxy tests: passed.
- Playwright: 11 E2E tests passed, including project create/edit, note/task operations, status changes, archive and restore.
- Dependency audit workflow: passed.

CI: https://github.com/arazshirafkan/wanger-architect/actions/runs/50934340813

## Scope boundaries

No file associations, object storage, collaboration, project roles, Gantt scheduling, resource allocation, invoicing, or AI project context. No hard-delete project endpoint; account deletion remains the destructive lifecycle path.

## Remaining acceptance gates

- Real staging acceptance with two distinct Google test accounts, including cross-account project/note/task access attempts and account deletion.
- Visual/accessibility review on desktop, mobile browser and real Telegram clients.
- No production deployment or provider provisioning is authorized by this phase.
