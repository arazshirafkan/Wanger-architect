# Phase E — Professional Project Management Acceptance

## Automated acceptance

- [x] Existing Phase 4 project CRUD, archive/restore, notes and task workflows remain green.
- [x] Migration `0013_project_management_plus` upgrades from `0012_ai_plan_limits`.
- [x] Project parent ownership is enforced; nesting is limited to one subproject level.
- [x] Project and task schedules reject due dates earlier than start dates, including partial updates against persisted values.
- [x] Schedule timestamps must include an explicit timezone.
- [x] Parent projects cannot be archived while active subprojects remain.
- [x] Task estimated and actual hours reject negative values.
- [x] Completing a task records `completed_at`; reopening clears it.
- [x] Dashboard counts active, paused, completed and archived projects correctly.
- [x] Dashboard counts task states, overdue tasks and completion percentage correctly.
- [x] Progress report returns task counts, effort totals, note count and active linked document count.
- [x] Project activity includes project and linked-file audit events, is owner-scoped and exposes no private audit metadata.
- [x] Project document listing is scoped by project and owner.
- [x] Account deletion still cascades through projects, subprojects, notes and tasks.
- [x] Frontend TypeScript, build, dependency audit and browser E2E pass.

## Simulated acceptance

The live Google/provider staging environment was not used. As requested, inaccessible dependencies were replaced with deterministic test users, fake authentication, PostgreSQL/Redis CI services and mocked file storage.

- [x] Cross-owner project and document access is denied in isolated user-context tests.
- [x] Create and edit projects with planned dates in browser E2E.
- [x] Create subprojects, enforce the one-level hierarchy and test parent archive safeguards.
- [x] Schedule tasks, update status and enter actual effort.
- [x] Associate, upload, download and delete a project document in browser E2E.
- [x] Verify dashboard and progress-report arithmetic against deterministic task data.
- [x] Verify English and Persian RTL project dashboards in browser E2E.
- [x] Verify migration upgrade, downgrade and re-upgrade in CI.

## Known boundaries

- One level of subprojects only.
- No task dependencies, Gantt chart, resource assignment, team collaboration or project roles.
- Project activity is an audit-derived timeline, not a separate editable activity stream.
- Live Google-account staging and physical assistive-technology review were not performed; deterministic owner-isolation and browser tests are the accepted substitutes for this implementation phase.
