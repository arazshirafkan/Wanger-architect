# Wanger Architect — Approved Roadmap

Planning and progress tracking; `docs/PRODUCT_BRIEF.md` is authoritative.

## Phase 0 — Inspect, reconcile and plan
Completed and merged into `main` via PR #1.

## Phase 1 — Foundation
Completed and merged into `main` via PR #2. FastAPI, configuration, async SQLAlchemy/PostgreSQL/Alembic, Redis boundary, logging/redaction, errors, health/readiness, Docker/Compose and backend CI are in place.

## Phase 2 — Central account, Google OIDC and Telegram
Implementation is stacked across Draft PRs #3, #4 and #5. The code includes Google OIDC keyed by verified `sub`, one-time nonce, Telegram initData proof/linking, opaque hashed access sessions, rotating refresh-token families, browser HttpOnly cookie + CSRF protection, per-device session inventory/revocation, Telegram bot/webhook adapter, account preferences and account deletion for the currently implemented auth schema.

Remaining gates: real Google OAuth configuration, staging bot and BotFather setup, provider-backed browser/Mini App/Bot tests, final same-site cookie/CORS topology, operator-access review and deployment-aware security testing. No merge or deployment has been performed.

## Phase 3 — Calculations
Implemented on Draft PR #6: pure calculation engine, SI normalization, authenticated rate-limited API and 13 tools (area, volume, scale, stairs, ramp, room, wall, flooring and paint). Latest inspected CI on PR head `cff602ca592fd8758d7cb74259ee0eb4df8f4f07` passed Ruff, mypy, Alembic/PostgreSQL, Docker build and 87 pytest tests; dependency audit passed. Conversational Telegram calculator flows and manual provider/client acceptance remain outstanding. Outputs are preliminary estimates, not regulatory or engineering approvals.

## Phase 4 — Shared frontend and Mini App
Implementation slice complete on Draft PR #7, stacked on Phase 3. React + TypeScript + Vite workspace, browser and Telegram Mini App adapters, Google OIDC nonce flow, account/session controls, Persian/English RTL/LTR shell and forms for all 13 calculators are implemented. Current PR head `259f77d798fb4e3e0dc861fa21c7ed2b18ecc2e4` passed backend CI (Ruff, mypy, Alembic/PostgreSQL, pytest, Docker build), frontend typecheck/production build and dependency audit.

Remaining gates: live Google provider acceptance, browser cookie/CSRF round-trip on the final same-site topology, Telegram client testing, full Persian localization of calculation outputs, accessibility/visual QA and browser automation. No deployment or merge is authorized. See `docs/PHASE_4_PROGRESS.md` and `docs/PHASE_4_ACCEPTANCE_RUNBOOK.md`.

## Phase 5 — Launch readiness
Staging/production config, hosting evaluation, Nginx/TLS, frontend/backend deployment, main-only CD with manual approval, webhook tooling, backup/restore, monitoring, privacy/terms drafts, account deletion completion, broadcast and security review. No production deploy without explicit approval.

## Phase 6 — AI
Provider adapter, usage/cost, per-tier quotas, request caps, global monthly budget, conversations, bilingual disclaimer, explicit opt-in for private project/file data. Non-AI features work without an API key.

## Phase 7 — Projects
CRUD, archive/restore, notes, tasks, file associations, pagination, owner checks, audit and AI documentation help.

## Phase 8 — Documents
PDF/JPEG/PNG/WebP; signature/size checks, EXIF removal, quotas, secure upload/download, pending deletion/outbox, retry/idempotency/recovery and opt-in image analysis.

## Phase 9 — Hardening
Threat model, dependency/container scans, load tests, rate tuning, accessibility, backup/restore, migration safety, privacy/deletion verification, documentation and risk closure.

Out of scope until separate written specification and explicit approval: Design Studio, Materials & Standards, Academy, payments/Stars, remote Hub, CAD/BIM and 3D. Independent browser Web App is current scope. Forced channel joining is prohibited.
