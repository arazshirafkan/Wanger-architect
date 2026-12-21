# Wanger Architect — Approved Roadmap

Planning only; not evidence of implementation. docs/PRODUCT_BRIEF.md is authoritative.

## Phase 0 — Inspect, reconcile and plan
Inspect repository, Git state, source, dependencies, tests, CI and docs. Confirm dedicated repository. Preserve Engineering Brief and approved amendments in PRODUCT_BRIEF.md. Reconcile Google identity, Telegram linking, independent browser access, no-forced-join, deletion and audit/privacy. Update supporting docs and CLAUDE. Stop for user review; no Phase 1 implementation in this amendment task.

## Phase 1 — Foundation
Pinned Python/uv, configuration, FastAPI, async SQLAlchemy/PostgreSQL/Alembic, Redis boundaries, logging/redaction, errors, headers/CORS, health/readiness, Docker/Compose, CI and docs. Automated: Compose, health/readiness, fail-fast config, migrations, errors/logs/headers/CORS, Ruff/mypy/pytest/Docker. Manual local setup.

## Phase 2 — Central account, Google OIDC and Telegram
Mandatory Google OIDC before protected access in every channel; central account by verified sub; secure sessions; Telegram proof-of-control linking and initData validation; bot auth gate, preferences, localized menu, rate limits, webhook/dedup, HubClient/StandaloneHub, admin roles. Tests include invalid/expired/wrong-audience tokens, same sub/same ID, duplicate prevention, anonymous access denial in all channels, link proofs/conflicts, initData, session/logout, ownership and admin audit. Manual Google sign-in/link in real Telegram.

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
