# Wanger Architect — Delivery Roadmap

This roadmap separates code integration from product and production acceptance. The original Engineering Brief in `docs/PRODUCT_BRIEF.md` remains the scope authority.

## Phase J — Public launch and growth

**Status: Phase J beta-preview scope complete and public static preview deployed; general availability remains blocked by live Phase I provider acceptance.**

- Bilingual public landing and privacy pages are prepared under `frontend/public/launch/`.
- Existing bilingual user guide is linked from the public landing page.
- Public GitHub issue forms provide structured bug and feature intake.
- Optional analytics is consent-first and disabled by default; only allowlisted page categories are counted in daily aggregate Redis counters, with a 90-day expiry and no user-level event records.
- An admin-only aggregate summary endpoint is available at `GET /api/v1/admin/telemetry/summary`.
- GitHub Pages workflow can publish the static public preview separately from the authenticated application.
- Public static preview is live at https://wanger-architect-public-preview.onrender.com/ (Render deploy reports `live`).

The landing page is a public preview, not a public application launch. Live Google/Telegram sign-in, durable object storage, external backup recovery, monitoring and deployed-host verification must pass before inviting general users or declaring a stable release. See `docs/PHASE_J_PROGRESS.md` and `docs/PHASE_J_ACCEPTANCE.md`.

## Phase I — Release infrastructure

**Status: source tooling and CI simulations are complete; the isolated Render staging API is deployed and readiness-healthy in provider logs. Real provider acceptance and production infrastructure remain open.**

- Render Free Frankfurt API service `wanger-architect-staging-api` is deployed at https://wanger-architect-staging-api.onrender.com with auto-deploy disabled.
- Deployment `dep-dcm4amegekts738bvla0` is reported Live. Application logs contain repeated HTTP 200 responses from `/api/v1/ready`. The readiness route probes the configured PostgreSQL and Redis dependencies. This is provider-log evidence, not independent external endpoint verification.
- Render Free PostgreSQL `wanger-architect-staging-db` is available but expires 22 January 2027 and has no managed backups.
- Render Free Key Value `wanger-architect-staging-kv` is available with persistence disabled. Neither datastore is suitable for real user data.
- The separate bilingual static preview is live at https://wanger-architect-public-preview.onrender.com/; it is not the authenticated application.
- Encrypted PostgreSQL backup, SHA-256 integrity verification and guarded isolated restore helpers are implemented; CI performs a restore into a separate disposable database.
- CI boots the built Docker API image against ephemeral PostgreSQL/Redis and checks liveness/readiness.
- Synthetic HTTPS monitor and optional HTTPS alert webhook are implemented. The scheduled monitor remains inactive/skipped until its staging URL and alert destination are configured and verified.
- Bounded manual k6 workflow, CodeQL security-extended analysis, Gitleaks full-history scanning and Trivy container scanning are configured.
- The Cloudflare Pages same-origin API proxy exists in source and has automated tests, but no Pages project/runtime has been deployed or accepted.
- Real Google OAuth and Telegram test-bot credentials/provider acceptance, durable S3-compatible storage, external encrypted backup destination and provider-to-provider restore, live alert delivery, real-host k6, external TLS/security verification and durable database/cache replacements remain outstanding.

**Release rule:** do not accept real user documents or declare general availability until the live gates in `docs/PHASE_I_ACCEPTANCE.md` pass. No paid resources, payment methods, auto-upgrades or production credentials are authorized.
## Phase H — Subscription and revenue

**Status: subscription foundation and sandbox acceptance merged into `main` (PR #38); real international billing remains blocked pending an approved provider, merchant jurisdiction and pricing.**

- Free, Student, Professional and Studio account tiers.
- Account-scoped subscription state and management API.
- Bilingual responsive subscription UI.
- Active subscription entitlements connected to the existing AI request, token, spend, image and output limits; explicit server-side admin overrides retain priority.
- Sandbox-only activation guarded to test/development; production checkout fails closed.
- Subscription expiration and cancellation-at-period-end handling, with audit events.
- Alembic migration and automated sandbox/expiry/override tests.

No real payment processor, approved price/currency, invoice, refund, tax or signed webhook integration exists. Project/file-storage/team-seat limits are not claimed because approved limits have not been defined. See `docs/PHASE_H_PROGRESS.md` and `docs/PHASE_H_ACCEPTANCE.md`.

## Phase D — AI Architect completion

**Status: implementation and automated verification merged to main via PR #33; real provider acceptance remains open.** It extends the existing AI gateway and preserves consent, owner-isolation, usage-reservation, retention, and audit guarantees.

- Server-selected OpenAI-compatible provider adapter and model allowlist; model selection in the UI, model-specific token pricing, and provider/model/price snapshots on each reservation. No client credentials, arbitrary endpoints, or unapproved model identifiers.
- Bilingual Persian/English architectural conversations.
- Free, Student, Professional, and Studio plan entitlements; per-minute rate limiting and per-day/monthly request, token, and spend ceilings with shared monthly budget protection. Higher tiers require a trusted server-side user-ID override. No payment processing or paid resource provisioning.
- Safe JPEG/PNG/WebP image analysis using configured vision models, separate per-image consent, strict byte/pixel checks, re-encoding and metadata stripping, and no image persistence.
- Structured editable/copyable Design Brief generation with explicit unknowns, assumptions, constraints, and open questions.
- Evidence-aware design decision comparison with normalized transparent criteria weights, option scoring validation, trade-offs, and uncertainty.
- Fake-provider and fake-vision tests, quota/concurrency/security tests, bilingual browser E2E, migration and full CI.

AI remains disabled until real provider pricing/tokenizer assumptions and budgets are independently verified. The implementation uses one configured OpenAI-compatible provider adapter at a time; it is not a multi-provider profile router. Fake-provider tests are not live-provider acceptance. See `docs/PHASE_D_AI_ARCHITECT_SCOPE.md` and `docs/PHASE_D_AI_ARCHITECT_PROGRESS.md`.

## Phase F — Document center and file analysis

**Status: source implementation and simulated automated acceptance complete on PR #36; live OCR/provider staging remains an operational gate.** This phase builds on the private file lifecycle from the earlier document-management work.

- Authenticated inline PDF and image previews with private/no-store response headers.
- Local PDF text extraction, image OCR and scanned-PDF OCR through Poppler/Tesseract; bounded file size, page count, image dimensions, OCR pages and execution time.
- Owner-scoped search over file names and extracted text.
- Drawing-text review that identifies likely plan/section/elevation labels, scale strings, room labels and dimension candidates. Results are explicitly heuristic and must be checked against the source.
- Logical document groups, numbered immutable versions, version listing and restore-as-new-version.
- Bilingual document-center UI, automated fake-storage/API tests, migration backfill and Docker runtime tooling.

This is not CAD/BIM parsing, geometric measurement, structural review, malware scanning, or production storage acceptance. The OCR executables are installed in the Docker image; real provider storage and external staging remain separate operational gates.

## Phase G — User experience and brand

**Status: implementation and automated acceptance merged to `main` via PR #37; exact-head and post-merge CI passed. Manual assistive-technology and live-provider acceptance remain operational gates.**

- Dedicated account-aware dashboard with live project/task metrics, upcoming work, recent projects, documents and saved calculations.
- Persistent first-steps onboarding checklist and bilingual in-product help center.
- Professional responsive shell, touch-friendly mobile navigation, desktop layout, Persian RTL and English LTR.
- Accessibility foundations: skip link, semantic landmarks, active-page state, keyboard focus, announced errors, progress semantics, reduced-motion, high-contrast and forced-colors support.
- User guide in `docs/USER_GUIDE.md`; automated browser coverage for dashboard data, onboarding, help, 320px layout, RTL, keyboard focus and representative contrast.

Automated tests use simulated Google identity, API responses and sample workspace data. They do not establish live provider acceptance or full WCAG 2.2 AA certification. Screen-reader, real-device and manual accessibility audits remain explicit release gates.
 
## Phase E — Professional project management

**Status: implementation and simulated automated acceptance complete; final CI passed.** This phase extends the existing project CRUD, notes, tasks and file subsystem with professional project workflows.

- One-level project/subproject hierarchy with owner-scoped parent validation.
- Planned project and task start/due dates, task status/priority, estimated and actual effort, and completion timestamps.
- Project documents associated with the existing private file store and selected by project name in the UI.
- Project progress reports: task-state counts, completion percentage, overdue work, effort totals, notes and linked document counts.
- Project activity timeline derived from append-only audit events.
- Management dashboard for project/task totals, completion and overdue indicators.
- Bilingual browser and Telegram Mini App interface.

The new implementation is tracked in `docs/PHASE_E_PROJECT_MANAGEMENT_PROGRESS.md` and `docs/PHASE_E_PROJECT_MANAGEMENT_ACCEPTANCE.md`. Do not mark the phase accepted until the final branch CI, migration checks, browser E2E and the available staging/manual acceptance gates are recorded. Fake tests are not live-provider acceptance.

## Phase A — Integration and stabilization

**Status: COMPLETE.** Consolidated PR #28 is merged into `main`; final candidate CI, dependency audit and post-merge `main` CI passed. See `docs/PHASE_A_INTEGRATION_REPORT.md`.

- Consolidate the existing stacked feature work without losing capabilities.
- Include AI retention and usage hardening alongside project and document work.
- Align README, roadmap, acceptance records and implementation status.
- Run a fresh full CI and dependency audit on the integrated branch.
- Review migration ordering, authorization boundaries, file lifecycle, AI cost/retention and webhook behavior.
- Open one consolidated PR to `main` only after the integrated branch is green.

**Exit gate: PASSED.** Full CI and dependency audit passed on the final candidate; migration head `0010_file_deletion` was verified; PR #28 was merged; post-merge main CI passed. Provider-backed and production acceptance remain later release gates.

## Phase B — Account and access acceptance

**Status: source implementation complete; additional fake-provider HTTP integration tests added; live staging/provider acceptance BLOCKED.** The Google OIDC, central Wanger identity, Telegram linking, browser cookies/CSRF, device sessions and webhook security code are already present on the Phase A-integrated `main` branch. The fake-provider suite exercises the real FastAPI login routes, nonce replay handling, browser cookie contract and actual Telegram HMAC validation, while substituting Google signature verification and persistence. It is not live Google or Telegram sign-in.

The repository Blueprint targets `main` with auto-deploy disabled. Free Frankfurt Render PostgreSQL and Key Value resources have been provisioned, but are not yet connected to an API service. The fake-provider suite passed exact-head CI: 177 backend tests total, including the HTTP route and ephemeral-PostgreSQL shared-account scenarios; frontend Playwright E2E 11 passed, along with Ruff, mypy, migration, Docker, frontend build and dependency audit. Live provider acceptance remains separate and blocked. The PostgreSQL free instance is temporary (expires 2027-01-22) and Key Value is volatile. Cloudflare Pages runtime, S3-compatible storage, staging Google OAuth client, Telegram test bot, live webhook delivery, cross-browser cookie behavior and backup/restore still require provider-side access and evidence.

See `docs/PHASE_B_ACCOUNT_ACCESS_REPORT.md`. **Do not mark Phase B complete until its live staging acceptance matrix passes.** No production deploy, production credential change, production webhook change, paid resource or AI enablement is included.

## Phase 1 — Foundation stabilization and integration

**Status: integrated into `main` through Phase A PR #28; source implementation and automated stabilization complete.**

- The previously stacked implementation for FastAPI/PostgreSQL/Redis, Google identity, Telegram linking, device sessions, calculations, shared React frontend, Pages proxy and security hardening was consolidated and merged.
- Superseded stacked PRs were closed after the consolidated merge.
- Live provider acceptance and staging deployment are tracked separately under Phase B.

**Exit gate for source integration: PASSED.** See `docs/PHASE_A_INTEGRATION_REPORT.md`.

## Phase 2 — Operational infrastructure and real staging acceptance

**Status: runbooks and a Render Blueprint plan prepared; no Wanger Architect API or database resources are provisioned.**

- Isolated Render staging Blueprint and Cloudflare Pages proxy plan are documented.
- The connected Render workspace contains only the unrelated Wanger-sec service; no Wanger Architect API service, Render PostgreSQL or Key Value exists. No Google OAuth staging client, Telegram test bot, Cloudflare Pages project, Neon/Upstash data stores or S3-compatible storage has been configured.
- Browser cookie/CSRF/refresh, Telegram Mini App, backup/restore and monitoring alert delivery still require real staging evidence.

**Exit gate:** approved no-cost resource plan, isolated staging deployed from reviewed `main`, all provider/client acceptance checks recorded, backup restore and alert delivery proven. No production deployment is implied.

## Phase 3 — AI Architect (initial gateway)

**Status: source implementation present and AI disabled by default; provider acceptance and operational gates remain open.**

- Provider-independent gateway, consent gates, usage reservations, monthly user/shared spend limits, unknown-outcome reconciliation, private conversations, retention controls and bilingual shared UI are implemented.
- AI remains disabled until provider pricing/tokenizer assumptions and budgets are independently validated.
- Recurring physical expiry cleanup and live provider acceptance remain launch gates.

See `PHASE_3_AI_ARCHITECT_PROGRESS.md` and `PHASE_3_AI_ARCHITECT_ACCEPTANCE.md`.

## Phase 4 — Project management

**Status: implementation and automated verification complete on Draft PR #22; real staging acceptance pending.**

- Owner-scoped project CRUD/listing, lifecycle state, archive/restore, notes and tasks are implemented in the backend.
- Database migration, ownership tests, audit events and account-deletion cleanup are included.
- A bilingual browser/Mini App project workspace supports project creation/editing, notes, tasks, status updates and archive/restore.
- The exact code head passed 149 backend tests, 11 Playwright E2E tests, Ruff, mypy, migration, Docker, frontend build and dependency audit.
- File associations, team collaboration, Gantt scheduling and AI project context remain out of scope.

See `PHASE_4_PROJECT_MANAGEMENT_PROGRESS.md` and `PHASE_4_PROJECT_MANAGEMENT_ACCEPTANCE.md`.

## Phase 5 — Documents and files

**Status: implementation and exact-head automated verification pass on Draft PR #25; not merged or operationally accepted.**

- PDF/JPEG/PNG/WebP upload and download, signature/type checks, owner-scoped access, project association, random storage keys, S3-compatible storage adapter and 20 MiB per-file limit.
- A 200 MiB per-account quota is serialized with a PostgreSQL transaction advisory lock.
- PR #25 contains the document module, migrations `0009_stored_files` and `0010_file_deletion`, durable deletion, retries, anonymization and maintenance operations.
- Deletion remains gated on a configured scheduler, provider-specific object deletion semantics and live storage acceptance. EXIF stripping and malware scanning are not implemented.
- No large file content in PostgreSQL and no claim of DXF/DWG/IFC/Revit support.

**Exit gate:** full PR chain merged in order; empty-to-head and upgrade migration checks pass; owner-isolation and quota tests pass; real S3-compatible upload/download/delete/retry and account deletion are verified in isolated staging; scheduled cleanup and alert delivery are proven.

## Phase 6 — Hardening and release

**Status: code-level hardening and exact-head automated verification pass on Draft PR #25; release acceptance remains incomplete.**

- Durable deletion state machine, bounded exponential retry, failure visibility, operator requeue, minimal deletion tombstones and account-deletion anonymization.
- Threat model, release checklist, dependency/container/secret scanning review, authorization review, load/rate-limit tests, accessibility, localization, backup/restore drills, migration safety, monitoring and incident/rollback runbooks.
- Automated checks do not replace live provider acceptance, manual accessibility review, restore drills or independent security review.
- Production release only after explicit approval and a separately reviewed deployment plan.

## Global constraints

- Keep the modular monolith; do not introduce microservices without measured need.
- Prefer free/no-card infrastructure. Do not start paid trials, add payment methods, or create paid resources.
- Never paste secrets into chat, issues or pull requests. Enter them only in provider secret managers.
- Do not change production credentials, webhooks, deployments or data without a separate explicit approval.
- Never treat mocked CI as live provider acceptance or engineering/code-compliance certification.

## Phase C — Architectural tools and calculation workflow

**Status: code and automated acceptance complete; live/manual acceptance remains open.** Exact-head CI passed (186 backend tests, 13 Playwright tests, migration and Docker checks). This product phase is distinct from the older numbered Phase 3 AI Architect entry below.

Scope:
- Audit all 13 original calculation tools, formulas, dimensional contracts, validation and numerical edge cases.
- Add four architect-oriented tools: unit conversion (length/area/volume), symmetric gable-roof geometry, slab concrete quantity, and site coverage/FAR indicators. Total catalog: 17.
- Normalize length dimensions to SI, retain explicit m2 area contracts, localize tool names, field labels, result labels, formulas, steps and warnings in Persian/English.
- Add explicit user-saved calculation snapshots with owner/project isolation, engine versioning, history pagination and deletion.
- Add bilingual browser Print → Save as PDF report containing title, timestamp, inputs, outputs, formulas, steps, assumptions, warnings and disclaimer.
- Add backend and browser E2E tests for new tools, polygon numerical stability, unit-aware stair defaults, history ownership, save/reopen and print action.

The browser print subsystem creates the PDF on the user's device; there is no server-side PDF renderer. All added roof, concrete and site outputs are preliminary geometry/quantity indicators, not structural design or planning/building-code approvals.
