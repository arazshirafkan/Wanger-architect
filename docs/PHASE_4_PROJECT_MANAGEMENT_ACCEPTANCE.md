# Phase 4 — Project Management Acceptance

## Automated acceptance

- [ ] Alembic upgrade from `0007_ai_conversations` creates all project tables, constraints and indexes.
- [ ] Create/list/read/update project works for the authenticated owner.
- [ ] Project list excludes archived records unless explicitly requested.
- [ ] Archive/restore is idempotent and archived projects reject content mutations.
- [ ] Notes and tasks can only be accessed through their owning project and authenticated owner.
- [ ] Invalid task status/priority and overlong content are rejected.
- [ ] Audit events are written for all project/note/task mutations.
- [ ] Account deletion removes projects and cascaded notes/tasks.
- [ ] Existing authentication, calculation, AI, proxy and browser tests remain green.

## Manual staging acceptance

- [ ] Create two independent Google test accounts.
- [ ] Create a project and child records as account A.
- [ ] Attempt to access project, note and task IDs as account B; every request must return 404.
- [ ] Archive and restore a project; verify default listing and mutation behavior.
- [ ] Delete account A and verify its projects, notes and tasks are gone while account B's data is unchanged.
- [ ] Verify Persian/English experience once the project UI is implemented.

## Explicitly out of scope

File storage/associations, collaboration, permissions beyond project ownership, Gantt charts, resource allocation, invoicing, document management, AI project context, and production deployment.
