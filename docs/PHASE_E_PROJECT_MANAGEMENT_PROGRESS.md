# Phase E — Professional Project Management

Status: merged into `main` via PR #35 (`bda09f4797b56390a0309d8198f237d554886986`); implementation and simulated automated acceptance complete. This phase extends the existing owner-scoped project workspace; it does not replace the Phase 4 implementation.

## Approved scope

- Projects and one-level subprojects.
- Task scheduling, due dates, priorities, status and effort estimates/actuals.
- Project documents associated with the existing private file store.
- Progress reporting with task completion, overdue work and effort totals.
- Project activity feed derived from append-only audit events.
- Management dashboard with project/task totals, completion and overdue indicators.

## Implemented in this branch

- Self-referencing project hierarchy with owner validation and a one-level nesting limit.
- Project planned start/due timestamps and task start/due timestamps.
- Task estimated/actual hours, nonnegative database constraints and completion timestamps.
- Dashboard API for project lifecycle counts, task status counts, overdue tasks, completion ratio and upcoming due work.
- Per-project report API for task progress, effort, notes and linked document counts.
- Subproject listing API.
- Project document listing API; uploads continue to use the existing private document subsystem and named project selector.
- Project activity feed sourced from project and linked-file audit events. The activity API is read-only and does not expose audit metadata or private content.
- Parent projects cannot be archived while active subprojects remain; subprojects must be archived first.
- Database-level date-order and nonnegative-effort constraints, plus timezone-aware timestamp validation.
- Bilingual UI additions for dashboard, subprojects, project progress, scheduling, actual task effort, documents and activity.

## Security and integrity

- Every project and child-resource operation remains owner-scoped.
- A parent project must belong to the authenticated user, be active, and itself be a root project.
- Archived projects cannot receive new tasks, notes, subprojects or files.
- Project documents are returned only when both project ID and file owner match the authenticated user.
- Activity feed returns event type and timestamp only; it does not return audit payloads.
- Project/task date ranges are validated both at schema and service boundaries.
- Effort values are nonnegative and bounded.

## Verification

Final simulated CI verification passed (run `51365534349`): 206 backend tests, 16 Playwright browser E2E tests, dependency audit, Ruff, Mypy, Alembic upgrade/downgrade/re-upgrade, Docker image build and container migration-head check. The new tests cover:
- Project/subproject creation and one-level hierarchy enforcement.
- Cross-owner parent rejection.
- Task scheduling and completion timestamps.
- Progress report arithmetic and effort totals.
- Dashboard aggregation.
- Activity feed access and audit-derived events.
- Invalid schedule rejection.

Live Google-provider staging was not used. Deterministic fake authentication, isolated test-user contexts, PostgreSQL/Redis CI services and mocked file storage were used as the approved substitutes.

## Remaining verification gates

- Full backend and frontend CI on the final branch head.
- Migration upgrade and downgrade checks.
- Browser E2E for the new management dashboard, subproject, schedule, report, activity and project-document flows.
- Two-account staging verification when real Google/provider access is available.
- Manual responsive, keyboard and screen-reader review.
- Confirm the existing upload/download/delete workflow still works with project associations.

## Scope boundaries

This phase does not add team collaboration, shared project roles, Gantt dependency graphs, resource leveling, invoicing, contracts, procurement, or AI-controlled project changes. Those require separate approved specifications.
