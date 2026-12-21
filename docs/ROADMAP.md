# Wanger Architect — Approved Roadmap

Planning and progress tracking; `docs/PRODUCT_BRIEF.md` is authoritative. Status below distinguishes code implemented on open PR branches from code merged into `main`, and automated checks from live provider acceptance.

## Phase 0 — Inspect, reconcile and plan
**Complete and merged** via PR #1.

## Phase 1 — Foundation
**Complete and merged** via PR #2. FastAPI, configuration, async SQLAlchemy/PostgreSQL/Alembic, Redis boundary, logging/redaction, errors, health/readiness, Docker/Compose and backend CI are in place.

## Phase 2 — Central account, Google OIDC and Telegram
**Implementation present on stacked Draft PRs #3, #4 and #5; not merged.** Includes Google OIDC keyed by verified `sub`, one-time nonce, Telegram initData proof/linking, opaque hashed access sessions, rotating refresh-token families, browser HttpOnly cookie + CSRF protection, per-device session inventory/revocation, Telegram bot/webhook adapter, preferences and account deletion for the currently implemented auth schema.

**Outstanding:** live Google OAuth, dedicated Telegram test bot and real Telegram client acceptance, final deployed cookie/CORS checks, operator-access review, and extending deletion orchestration when project/document/AI data stores exist.

## Phase 3 — Calculations
**Implementation present on Draft PR #6; not merged.** Pure calculation engine, SI normalization, authenticated rate-limited API and 13 tools covering area, volume, scale, stairs, ramp, room, wall, flooring and paint. Automated backend checks have passed on the recorded PR head. Outputs remain preliminary estimates, not regulatory or engineering approvals.

**Outstanding:** conversational Telegram calculator flows, broader hand-checked/manual acceptance and real client acceptance.

## Phase 4 — Shared frontend and Mini App
**Implementation present on stacked Draft PRs #7 and #8; not merged.** React + TypeScript + Vite browser app and Telegram Mini App adapters, Google OIDC nonce flow, account/session controls, Persian/English RTL/LTR shell, all 13 calculator forms, browser session restore/refresh E2E and Mini App auth contract tests. Browser E2E, TypeScript, Vite build and dependency audit have passed on recorded heads.

**Outstanding:** real Google sign-in, actual HTTPS cookie/CSRF/refresh round-trip, live Telegram clients and iframe-origin confirmation, visual/accessibility QA on real devices, and any remaining localization gaps. See `docs/PHASE_4_ACCEPTANCE_RUNBOOK.md`.

## Phase 5 — Launch readiness
**Partially implemented on stacked Draft PRs #10–#13; not merged.** Local Compose ports are loopback-bound; CSP Report-Only headers and verification are present; Cloudflare Pages same-origin API proxy and Node tests are present; deployment and acceptance runbooks document a no-card/free-only staging candidate topology.

**Outstanding and deliberately deferred:** actual Cloudflare/Render/Neon/Upstash provisioning and runtime acceptance, Google OAuth client setup, Telegram test bot, TLS/cookie/provider acceptance, production deployment, main-only CD with manual approval, operational backup/restore drills, monitoring/alerting, webhook operational tooling, broadcast controls, and final operator/security review. Do not mark this phase complete based on mocked CI. No production deployment is authorized by this roadmap.

Privacy/terms drafts and deletion orchestration across future data stores must be completed before public launch. No production data or secrets belong in staging.

## Phase 6 — AI
**Gateway and initial cost-control slice implemented on Draft PR #15; not merged or enabled by default.** Provider-independent contract, OpenAI-compatible adapter, authenticated endpoint, explicit per-request consent, bounded requests, per-user Redis minute limit, PostgreSQL usage reservation ledger, per-user monthly request quota and shared monthly spend cap. PostgreSQL advisory transaction locking serializes budget reservations across API instances. Unknown provider outcomes retain their reserved budget.

**Outstanding before public enablement:** validate reservation estimates against the chosen provider tokenizer/pricing, document the manual provider-verification procedure for the implemented admin reconciliation API, conversations/context, frontend and Telegram flows, privacy controls and deletion/retention orchestration, provider-backed acceptance and broader bilingual UX. Project/file context is not sent. AI configuration requires a positive monthly budget and both token prices; AI remains disabled by default.

## Phase 7 — Projects
**Not started.** CRUD, archive/restore, notes, tasks, file associations, pagination, strict owner checks, audit and optional AI documentation help. Account deletion must orchestrate these records and related storage safely.

## Phase 8 — Documents
**Not started.** PDF/JPEG/PNG/WebP; content/signature/size checks, EXIF removal, quotas, secure upload/download, pending deletion/outbox, retry/idempotency/recovery and opt-in image analysis. Do not rely on ephemeral application filesystems for durable user documents.

## Phase 9 — Hardening
**Not started as a dedicated completion phase.** Threat model, dependency/container scans, load tests, rate tuning, accessibility, backup/restore drills, migration safety, privacy/deletion verification, documentation and risk closure. Some controls already exist in earlier PRs; this phase requires a consolidated evidence-based review, not duplicate implementation.

## Merge and release policy
- PRs #3–#15 are stacked and currently open Draft PRs; do not merge a child independently of its parents.
- A green CI run proves only the checks actually executed. It does not prove live provider, browser, Telegram, backup, monitoring or production acceptance.
- No paid service, card-required trial, paid domain, production credential, production webhook change, or production deployment without separate explicit approval.
- Keep the approved product scope unchanged. Out of scope until separate written specification and explicit approval: Design Studio, Materials & Standards, Academy, payments/Stars, remote Hub, CAD/BIM and 3D. Independent browser Web App is in scope. Forced channel joining is prohibited.


**Operator reconciliation follow-up:** PR #15 now includes active-admin-only, paginated unknown-reservation review and an audited reconciliation endpoint that accepts independently verified provider token counts. It does not verify the provider dashboard itself; operator verification and matching price configuration remain required.


**Phase 6 conversation slice implemented on Draft PR #16, not merged:** owner-scoped conversation/message persistence, explicit separate external-processing and history-storage consent, bounded context (20 messages/20,000 characters), 100-message cap, user delete-one/delete-all, account-deletion purge, 30-day configurable expiry and audited admin cleanup endpoint. Shared bilingual AI UI is available in the browser and Telegram Mini App; bot `/architect` opens the Mini App. Remaining: recurring scheduled physical cleanup, native Telegram bot-chat AI, provider acceptance/tokenizer validation, tier quotas and privacy operational review. AI remains disabled by default.
