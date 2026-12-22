# Phase 4 — Project Management

Status: first complete implementation slice on `feat/phase-4-project-management`. This is a project workspace foundation, not a construction ERP or scheduling system.

## Implemented in this slice

- Owner-scoped project create, list, read and update APIs.
- Project lifecycle states: active, paused, completed, archived.
- Soft archive and restore; archived projects are excluded from default lists and cannot be edited until restored.
- Project notes with bounded title/body sizes and owner-scoped list/create/delete.
- Project tasks with bounded fields, status, priority, optional due date, and owner-scoped list/create/update/delete.
- Database-level status/priority constraints, cascading foreign keys, and indexes for owner/project/date access.
- Audit events for project, note and task mutations.
- No hard-delete project endpoint; data deletion remains governed by account-deletion orchestration.
- No file associations, object storage, team collaboration, Gantt scheduling, billing, or AI project context in this slice.

## Security model

Every project lookup includes both the project ID and authenticated owner ID. Child note/task reads and mutations include project ID and owner ID as well. Cross-account IDs return 404 rather than confirming that another user's records exist. The API does not accept an owner ID from request bodies.

## Verification

The phase branch adds PostgreSQL migration `0008_projects` after `0007_ai_conversations`. CI must verify migration upgrade, model metadata, owner-isolation tests, API CRUD/archive/task/note tests, Ruff, mypy, Docker build, frontend build and existing browser tests before this phase is accepted. No test result is claimed until GitHub Actions runs on this exact branch head.

## Remaining

- Frontend project dashboard and Telegram Mini App screens.
- Live staging API acceptance and manual authorization tests across two distinct accounts.
- Full account deletion test proving project/note/task content is purged.
- Product decisions for collaborators, project roles, file links and AI project context.
- No production deployment or provider provisioning is authorized by this phase.
