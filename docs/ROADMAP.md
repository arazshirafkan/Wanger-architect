# Wanger Architect — Roadmap

This roadmap reflects the approved phase sequence and known scope amendments. It is a planning document, not evidence that any phase has been implemented.

## Phase 0 — Inspect and plan

- Inspect repository, Git state, existing source, dependencies, tests, CI, and documentation.
- Confirm the repository contains no unrelated Wanger product code.
- Store the original Engineering Brief verbatim in `docs/PRODUCT_BRIEF.md`.
- Incorporate approved amendments and resolve conflicts.
- Maintain `CLAUDE.md` below 200 lines.
- Produce an evidence-based inspection report.

**Status:** Partially complete. Repository inspection is recorded. Verbatim source brief remains outstanding; Phase 0 is not signed off.

## Phase 1 — Foundation

- Establish the pinned Python toolchain and dependency lock.
- Establish project/package structure and configuration.
- Set up FastAPI application foundation and health/readiness boundaries.
- Set up SQLAlchemy async, PostgreSQL integration, and Alembic.
- Set up Redis configuration and infrastructure only to the extent required by the approved design.
- Establish Ruff, mypy, pytest, Docker Compose, and GitHub Actions checks.
- Add foundational documentation and architecture boundaries.

## Phase 2 — Users, authentication, and Telegram

- Implement mandatory Google OpenID Connect authentication.
- Implement secure application sessions and account lifecycle.
- Implement one central internal Wanger Architect account per verified Google identity.
- Implement secure Telegram identity linking; Telegram must not create a standalone account.
- Implement Telegram Bot flows and server-side Telegram Mini App validation.
- Test cross-channel identity, duplicate prevention, ownership, and authorization.

## Phase 3 — Calculation engine

- Implement the approved area, volume, scale, stair, ramp, room-planning, wall, flooring, and paint calculations.
- Keep the calculation engine pure and independent of database/network/UI.
- Normalize supported Persian and Arabic-Indic numeric input.
- Document formulas, precision, rounding, assumptions, and warnings.
- Test edge cases and invalid/ambiguous inputs.

## Phase 4 — Shared frontend and Telegram Mini App

- Build the shared React/TypeScript frontend.
- Support Telegram Mini App and independent browser runtime adapters.
- Implement responsive layouts, RTL/LTR, localization, and accessible interactions.
- Integrate the shared backend API and Google Sign-In flow.
- Ensure Telegram-specific SDK use is optional outside Telegram.

## Phase 5 — Launch readiness

- Complete deployment configuration for staging and production.
- Verify authentication, security headers, CORS, CSP, rate limits, logging, and operational health.
- Establish backups and perform a restore test.
- Add deployment approval gates and release checks.
- Verify the production frontend hosting choice separately from backend hosting.

## Phase 6 — AI

- Implement provider abstraction and at least one approved real provider adapter.
- Enforce per-account quotas, request caps, and global monthly budget limits.
- Track usage/cost and handle typed provider errors.
- Ensure non-AI functionality works without provider credentials.
- Require explicit user intent before sending project files or private project data to AI.

## Phase 7 — Projects

- Implement project CRUD, archive/restore, notes, tasks, file associations, pagination, and owner enforcement.
- Add appropriate audit events and authorization tests.

## Phase 8 — Documents

- Support only the approved file types and limits.
- Validate file signatures, enforce size limits, remove EXIF where applicable, and use random storage keys.
- Use short-lived download access.
- Implement reliable pending-deletion and retry/recovery behavior.
- Do not add server-side PDF parsing unless separately approved.

## Phase 9 — Hardening

- Complete security, privacy, authorization, abuse, and operational reviews.
- Verify account deletion and retention policies.
- Test backups, restoration, migration safety, and failure recovery.
- Review dependency and secret scanning results.
- Close or explicitly accept remaining launch risks.

## Explicitly out of scope until separately specified

- Design Studio.
- Materials database and standards/regulations engine.
- Academy.
- Payments and Telegram Stars.
- Live remote Wanger Hub integration without a real approved API contract.
- CAD/BIM authoring and editing, including DWG, DXF, IFC, and Revit workflows.
- A separate standalone product/backend or microservice architecture.

Changes to this scope require explicit user approval and an update to the authoritative Engineering Brief.
