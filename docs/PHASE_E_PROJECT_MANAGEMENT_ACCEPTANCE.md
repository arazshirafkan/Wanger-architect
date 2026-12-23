# Phase E — Professional Project Management Acceptance

## Automated acceptance

- [ ] Existing Phase 4 project CRUD, archive/restore, notes and task workflows remain green.
- [ ] Migration `0013_project_management_plus` upgrades from `0012_ai_plan_limits`.
- [ ] Project parent ownership is enforced; nesting is limited to one subproject level.
- [ ] Project and task schedules reject due dates earlier than start dates, including partial updates against persisted values.
- [ ] Schedule timestamps must include an explicit timezone.
- [ ] Parent projects cannot be archived while active subprojects remain.
- [ ] Task estimated and actual hours reject negative values.
- [ ] Completing a task records `completed_at`; reopening clears it.
- [ ] Dashboard counts active, paused, completed and archived projects correctly.
- [ ] Dashboard counts task states, overdue tasks and completion percentage correctly.
- [ ] Progress report returns task counts, effort totals, note count and active linked document count.
- [ ] Project activity includes project and linked-file audit events, is owner-scoped and exposes no private audit metadata.
- [ ] Project document listing is scoped by project and owner.
- [ ] Account deletion still cascades through projects, subprojects, notes and tasks.
- [ ] Frontend TypeScript, build, dependency audit and browser E2E pass.

## Manual staging acceptance

- [ ] Create two independent Google test accounts.
- [ ] Verify account B cannot access account A's projects, subprojects, tasks, reports, activity or documents.
- [ ] Create and edit a project with planned dates.
- [ ] Create a subproject and verify the nesting limit.
- [ ] Schedule tasks, update their status and enter actual effort.
- [ ] Upload, download and delete a document linked to a project.
- [ ] Verify dashboard and report arithmetic against known task data.
- [ ] Verify Persian and English layouts on desktop, mobile browser and Telegram Mini App.
- [ ] Verify keyboard navigation and screen-reader labels.

## Known boundaries

- One level of subprojects only.
- No task dependencies, Gantt chart, resource assignment, team collaboration or project roles.
- Project activity is an audit-derived timeline, not a separate editable activity stream.
- Real staging acceptance is not established by fake-provider tests.
