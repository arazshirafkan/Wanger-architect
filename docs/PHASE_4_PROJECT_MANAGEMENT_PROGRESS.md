# Phase 4 — Project Management

Status: implementation slice on Draft PR #22. Backend and frontend code are present; the exact final branch head must pass CI and real two-account staging acceptance before the phase is accepted.

## Implemented

- Owner-scoped project create, list, read and update APIs.
- Project lifecycle states: active, paused, completed and archived.
- Soft archive and restore; archived projects are excluded from default lists and reject edits/content creation until restored.
- Project notes: create, list and delete.
- Project tasks: create, list, update status/priority and delete; optional due date is supported by the API.
- Database migration `0008_projects`, status/priority constraints, foreign keys and query indexes.
- Audit events for project, note and task mutations.
- Account deletion explicitly purges owned projects; database cascades remove associated notes and tasks.
- Bilingual browser/Telegram Mini App workspace for creating and editing projects, adding/deleting notes and tasks, changing task status, and archiving/restoring projects.
- Browser E2E scenario covers the project workflow and its API contracts.

## Security model

Every project lookup includes both the project ID and authenticated owner ID. Child note/task reads and mutations include project ID and owner ID. Cross-account IDs return 404. The API never accepts an owner ID from request bodies. Archived projects are read-only until restored.

## Scope boundaries

No file associations, object storage, collaboration, project roles, Gantt scheduling, resource allocation, invoicing, or AI project context. No hard-delete project endpoint; account deletion remains the destructive lifecycle path.

## Verification

A previous exact head passed Ruff, mypy, Alembic upgrade, 149 backend pytest tests, Docker build, frontend dependency audit, TypeScript, Vite build, security-header checks, Pages Proxy tests and Playwright E2E. Further UI edit/delete coverage and project field validation were then added; the final branch head is undergoing a fresh CI run. The acceptance runbook still requires manual two-account staging verification.

## Remaining

- Final CI on the current head.
- Live staging API acceptance with two distinct Google test accounts.
- Visual/accessibility review on desktop, mobile browser and real Telegram clients.
- Confirm account deletion purges all project content without affecting another user's records.
- No production deployment or provider provisioning is authorized by this phase.
