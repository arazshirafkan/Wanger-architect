# Wanger Architect — Approved Roadmap

Planning and progress tracking; docs/PRODUCT_BRIEF.md is authoritative.

## Phase 0 — Inspect, reconcile and plan
Completed and merged into main via PR #1. Dedicated repository verified, Engineering Brief preserved with approved addendum, supporting architecture/security/database/API/deployment/calculation docs created.

## Phase 1 — Foundation
Completed and merged into main via PR #2. Python/uv, FastAPI, configuration, async SQLAlchemy/PostgreSQL/Alembic, Redis boundary, logging/redaction, errors, headers/CORS, health/readiness, Docker/Compose and CI implemented. CI verified Ruff, mypy, migration, pytest, Docker build and dependency audit. Five tests passed at Phase 1 acceptance.

## Phase 2 — Central account, Google OIDC and Telegram
In progress on PR #3 (feat/phase-2-central-auth). Implemented so far: central user/identity/session/audit models; Google ID token verification keyed by verified sub; Telegram Mini App initData HMAC/freshness validation; combined Google + Telegram proof for Mini App login; conflict-safe identity linking/unlinking; opaque hashed bearer sessions with expiry/revocation; Redis auth/bot rate limiting; bilingual Bot /start, /account and /help with Mini App sign-in handoff; webhook secret validation and retry-safe update deduplication; initial Alembic migration and protected account API. Latest inspected CI on commit 6f4da6e passed Ruff, mypy (26 source files), Alembic migration, 25 pytest tests (one upstream deprecation warning), Docker build and dependency audit. Automated green status does not complete the phase; see docs/PHASE_2_PROGRESS.md for manual/provider and remaining acceptance gaps.

Phase 2 remaining: admin operational endpoints; session refresh/rotation and browser cookie/CSRF decision; full PostgreSQL lifecycle/concurrency tests; actual Google OAuth client configuration and manual browser/Mini App/Bot verification. Do not merge until these are complete and acceptance is approved.

## Phase 3 — Calculations
Approved tools, normalization, API and bot flows, CALCULATIONS.md. Automated normal/boundary/invalid/hand-checked/property tests; manual Persian rendering/results.

## Phase 4 — Shared frontend and Mini App
One React frontend for browser and Telegram; browser does not require Telegram. Google OIDC, environment adapters, responsive desktop/tablet/mobile, RTL/LTR, themes, accessibility, dashboard, calculators/account. Automated frontend/auth/RTL/environment/parity tests; manual browser and Telegram clients.

## Phase 5 — Launch readiness
Staging/production config, hosting evaluation, Nginx/TLS, frontend/backend deployment, main-only CD with manual approval, webhook tooling, backup/restore, monitoring, privacy/terms drafts, account deletion, broadcast and security review. No production deploy without explicit approval.

## Phase 6 — AI
Provider adapter, usage/cost, per-tier quotas, request caps, global monthly budget, conversations, bilingual disclaimer, explicit opt-in for private project/file data. Non-AI features work without key.

## Phase 7 — Projects
CRUD, archive/restore, notes, tasks, file associations, pagination, owner checks, audit, AI documentation help.

## Phase 8 — Documents
PDF/JPEG/PNG/WebP; signature/size checks, EXIF removal, quotas, secure upload/download, pending deletion/outbox, retry/idempotency/recovery and opt-in image analysis.

## Phase 9 — Hardening
Threat model, dependency/container scans, load tests, rate tuning, accessibility, backup/restore, migration safety, privacy/deletion verification, docs and risk closure.

Out of scope until separate written spec and explicit approval: Design Studio, Materials & Standards, Academy, payments/Stars, remote Hub, CAD/BIM and 3D. Independent browser Web App is current scope. Forced channel joining is prohibited.
