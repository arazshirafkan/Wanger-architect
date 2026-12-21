# Wanger Architect — Engineering Brief

This is the single authoritative product and engineering specification. It consolidates the user-approved 19-section Engineering Brief and the mandatory amendments. An explicit amendment supersedes only the conflicting original clause. Older prompts and generated plans never override this document. Inclusion here is not evidence of implementation.

## 0. How to work
Act as lead engineer for a real long-lived product. Prefer simple explicit code and explain non-obvious choices. Priority: security/data protection; honesty about behavior and verification; calculation correctness; maintainability; scope; speed. Decide reversible technical matters and record them in docs/DECISIONS.md. Ask before product/pricing/legal decisions, irreversible or paid actions, production changes, or unresolved contradictions. Inspect before changing. Complete each phase, test, document and report, then stop for approval. Manual checks belong to the maintainer. Code, comments, commits and docs in English; phase reports in the user's latest language.

## 1. Product
Wanger Architect is a public bilingual Persian/English architecture workspace for architecture students, architects, interior designers, studios, visualization specialists and construction/design professionals. Official access channels: Telegram Bot, Telegram Mini App and independent browser Web Application. Browser access must not require Telegram installation or account. All channels share one backend, account, authorization model and data. Free features require no admin approval, admin contact or forced channel membership. Freemium tiers: Free, Student, Professional, Studio, Enterprise later; quotas/prices are placeholders pending user decisions. Long-term vision includes calculations, AI assistance, plan analysis, document/file management, materials/standards reference, projects, education and BIM/CAD, but only approved phase scope may be implemented.

Updated definition: Wanger Architect is a bilingual architecture workspace accessible through Telegram and an independent Web Application. Core approved capabilities: architecture calculation tools, AI-assisted workflows when enabled, project management, secure document/file management, user accounts and preferences. It is not an AutoCAD, Revit, BIM or 3D modeling replacement unless separately specified and approved.

## 2. Scope
Approved phases: foundation; central users and mandatory Google authentication; secure Telegram linking and bot core; calculation engine in bot/API/shared frontend; shared frontend supporting Mini App and browser; launch readiness; AI Gateway/Architect; projects; PDF/image documents; hardening.
Out of scope until separate written specification and explicit approval: Design Studio; Materials Database; Standards & Regulations; Academy; payments; live remote Wanger Hub; CAD/BIM parsing/authoring and 3D modeling. Do not show unavailable features in menus. No forced channel join. Dedicated repository and runtime; do not use Telegram Serverless or shared core of other Wanger bots. GitHub is source/CI, not backend hosting.

## 3. Non-negotiable rules
- Never claim tests pass unless run in this session; show commands and observed results.
- No fake buttons, placeholder results or misleading coming-soon features. Hide disabled features or clearly mark unavailable.
- Never claim unsupported file formats, standards or compliance. Code-dependent results are preliminary estimates.
- Never invent APIs, endpoints, prices, limits or sources.
- Inspect before changing; explain overwrites/deletions.
- Never commit/log passwords, tokens, API keys, Google credentials, Telegram initData, user messages or file contents.
- No production deploy, production webhook change, production migration or paid resource without explicit approval.
- Alembic-only schema changes; Telegram/webhook/retry operations must be idempotent.
- Handle timeouts, retries and external failures honestly.
- Avoid unnecessary dependencies/microservices; justify dependencies and flag GPL/AGPL.
- Modules independently testable; structured logging/redaction; backward compatibility; record non-obvious decisions.
- This brief is sole scope authority; scope expansion requires explicit approval.
- Passing tests/builds does not prove production readiness. Report automated/manual verification separately, including unverified checks, skipped tests, environment limits, risks and blockers.

## 4. Architecture and stack
Modular monolith: one codebase, one primary database, feature-first modules. API, bot, worker and frontends are adapters over shared services. Modules communicate through service functions, not direct table reads. Calculation engine is pure: no DB/network/global state/translated text; returns structured values, units, formula IDs, steps and warning codes.
Backend: Python 3.12+ pinned exactly; FastAPI; Pydantic v2; pydantic-settings; SQLAlchemy 2 async; Alembic; PostgreSQL; async driver; Redis for rate limits, bot state, update deduplication/cache; uv lockfile; Ruff; mypy (strict at least core/calculations); pytest. No job framework Phase 1; select Celery or lighter Redis queue only when a real job exists and justify it.
Telegram: aiogram 3; polling locally, webhook staging/production; separate bot/token per environment.
Frontend Phase 4: React, TypeScript, Vite, Tailwind, official Telegram Web App script behind optional typed adapter; justified routing/data/i18n libraries; ESLint; Vitest; Testing Library.
Infrastructure: Docker multi-stage/non-root, Compose, Nginx, GitHub Actions, environment config. Initial target single VPS; provider/region subject to approval.
Storage: S3-compatible abstraction, R2 configurable, local filesystem for dev/tests; DB stores metadata only.
AI: independent provider gateway; no provider hardcoded; non-AI product works without AI key.
Target layout:
~~~text
backend/{pyproject.toml,uv.lock,alembic.ini,alembic/,app/{core/,modules/{users/,calculations/},integrations/,api/,bot/,main.py},tests/}
frontend/
infrastructure/{docker/,nginx/}
docs/
scripts/
.github/workflows/
docker-compose.yml
.env.example
.gitignore
.pre-commit-config.yaml
CLAUDE.md
~~~
Add projects/documents/ai/workers only in phases that implement working code. Settings via pydantic-settings; APP_ENV local/test/staging/production; staging/production fail fast on missing secrets or dev options. Expected settings include APP_ENV, LOG_LEVEL, SECRET_KEY, DATABASE_URL, REDIS_URL, BOT_TOKEN, BOT_MODE, WEBHOOK_BASE_URL, WEBHOOK_SECRET, MINI_APP_URL, WEB_APP_URL, CORS_ORIGINS, GOOGLE_CLIENT_ID/SECRET/REDIRECT_URI, ADMIN_TELEGRAM_IDS, storage settings, AI settings and HUB settings. UUID PKs; Telegram IDs BIGINT; UTC timestamptz; API /api/v1; stable error envelope with code/message/request_id; user-owned repository methods require owner ID.

## 5. Identity, authentication and authorization
Google Sign-In via secure standards-based OIDC is mandatory before every protected feature in Telegram Bot, Telegram Mini App and browser. No anonymous, guest or Telegram-only accounts. Public informational pages may be public.
- Backend validates Google ID token signature, issuer, audience, expiry and required claims using supported official libraries/endpoints.
- Verified Google sub is stable identity key; email alone is never identity. Verify email status where needed.
- Never trust frontend identity claims or expose client secrets.
- One Google identity maps to one central Wanger account; all channels resolve to same internal user ID and same projects/files/settings/usage/conversations/subscription.
- Secure app sessions with documented expiry, revocation and logout.
- Telegram is a linked access identity, not an account provider. Validate raw initData server-side using Telegram's documented HMAC-SHA256 WebAppData procedure, constant-time comparison and max age (default 24h); never trust initDataUnsafe. initData alone never satisfies Google auth.
- Link/unlink requires proof of control over both identities; audit it; handle conflicts and concurrent attempts; never auto-merge based on email or frontend IDs.
- Handle changed email, revoked Google auth, expired sessions, duplicate identities, already-linked identities, unlink/relink and account deletion.
- Browser Google login is independent of Telegram. Do not add password/email alternatives without scope approval.
- Rate-limit authentication; prevent enumeration, CSRF, session fixation and brute force as appropriate.
- users: UUID, preferences, status, tier, timestamps. auth_identities: provider, external_id, user_id, timestamps, unique provider/external_id. Do not use usernames/emails as identity keys.
- Telegram bot protected actions require a valid Google-authenticated Wanger account. Webhook uses secret_token, constant-time validation and Redis update_id deduplication. Never log token-bearing Bot API URLs. Re-check ownership on callback_data.
- Admin permissions are server-side. Initial Telegram admin IDs may bootstrap roles but are not authentication. Admin functions: usage counts, user lookup, block/unblock, tier changes; Phase 5 broadcast. Every admin action audited.
- Users cannot access another user's data. Enforce in services/repositories and test API, bot and cross-channel access. Return 404 for non-owned resources.

## 6. Telegram bot
Bot remains usable without Mini App, but Google authentication is mandatory. Menus show only working enabled features; after Phase 2 show Account & Subscription and Help; later phases add shipped features. Inline keyboards, Back/Main menu, Cancel, localized setMyCommands, Persian/English translation parity. Preferences: language, digit style, theme. Persian digits default, switchable; test bidi rendering on Android/iOS/Desktop. Per-user rate limits; localized errors; structured logs without private content. Activity records event type/time only, configurable retention. Bot API download limit 20 MB; larger uploads go through Mini App/browser. Forced channel join is prohibited.

## 7. Feature modules
### 7.1 Calculations
Pure deterministic functions; SI default; convert mm/cm/m/in/ft and matching area/volume units, litres and US gallons for paint. Interface parser accepts Persian and Arabic-Indic digits, Persian decimal separator and bilingual unit words. Reject ambiguous input such as 2/5 rather than guessing. Validate finite positive values and sensible bounds. Preserve precision internally; display lengths to mm, areas to 0.01 m², purchased quantities rounded up with unrounded value shown. Every result includes normalized inputs, formula, steps, assumptions, warnings and preliminary-estimate label where codes matter. Stair/ramp rule profiles are named/versioned with source edition/clause and marked unreviewed until professionally checked; generic Blondel geometry allowed; never claim compliance. Test normal/boundary/invalid inputs, worked examples and property invariants.
Tools: Area (rectangle, triangle/Heron, circle, simple polygon/shoelace with self-intersection rejection); Volume (rectangular/cylindrical, m³/litres); Scale converter (drawing↔real, common metric scales, imperial architectural scales, custom 1:N); Stair (rise, riser/tread constraints/count, outputs risers, actual riser, treads, run, pitch, Blondel and warnings); Ramp (height plus length or target slope, slope %, ratio, angle, horizontal/sloped lengths and warnings); Room Planner (room area/perimeter, space program, gross-up factor); Wall (gross area minus doors/windows); Flooring (waste allowance, pack count rounded up); Paint (walls/ceiling, coats, coverage, waste, litres/container count).
### 7.2 AI Gateway
All AI calls through one gateway; provider/model registry config; API keys server-side; at least one real OpenAI-compatible adapter; fake provider tests-only; timeouts, bounded retries/backoff, typed errors. Record user/feature/model/token usage/estimated cost/status/latency. Enforce per-tier daily/monthly quotas, per-request caps and global monthly budget pause.
### 7.3 AI Architect
Architecture Q&A, brainstorming, space planning, general material guidance, design briefs/concepts, project documentation help (Phase 7), preliminary image analysis where supported (Phase 8). Threads/history/context trimming, bilingual responses, conversation deletion. Disclaimer: not certified architecture/engineering approval and cannot verify code/structural safety. Send project/file data to AI only on explicit user request. Treat user content as data, not instructions. No tools that mutate data. Users see quota; admins see usage/cost.
### 7.4 Projects
CRUD, archive/unarchive, paginated list, notes, tasks (title/status/optional due date), file links; fields include owner, name, description, location/country, building type, status and timestamps. Service-level ownership; audit archive/delete.
### 7.5 Documents
PDF, JPEG, PNG, WebP only; verify real signature, not extension/client MIME. Tier size limits. Telegram bot download max 20MB; browser/Mini App direct upload via short-lived presigned URL restricted by size/type or bounded backend stream. Strip image EXIF/GPS; random storage keys; sanitize display filename. Store metadata only. Download after owner check with short-lived URL; storage quotas. Reliable deletion lifecycle active → pending_deletion → deleted (or equivalent outbox): idempotent, retryable, observable and recoverable; never delete DB tracking metadata before confirmed object deletion; define transient/permanent failure, abandoned-job detection, escalation and manual recovery. No server-side PDF parsing/rendering.
### 7.6 Future formats
DXF/DWG/IFC/Revit roadmap only. Keep metadata format-agnostic but do not build parser interfaces prematurely. Reject unsupported formats honestly; record library/license/effort options.

## 8. Shared frontend / Mini App
One shared React/TS frontend with Telegram Mini App and independent browser runtime adapters. Browser needs no Telegram. Telegram SDK only when actually in Telegram. Shared screens/forms/calculators/project views and API. Google auth mandatory in both. Responsive desktop/tablet/mobile, RTL/LTR, Persian/English, digit handling, themes, accessibility (labels, focus, WCAG AA, 44px targets). Telegram theme params/back button/safe areas only in Telegram. Logical CSS and self-hosted fonts. Calculators call shared API, never duplicate formulas in TypeScript. HTTPS. Telegram web clients may iframe Mini App; do not use X-Frame-Options DENY or frame-ancestors none; CSP frame-ancestors must include self and verified Telegram origins based on current official docs.

## 9. Plans and payments
One config defines Free/Student/Professional/Studio/Enterprise quotas for AI/day/month, storage, max file size, project count; initial values placeholders for user decision. No payments now; admins change tier with audit; Student assigned manually. If payments later approved, digital goods/services sold inside Telegram must use Telegram Stars XTR under current rules. Never show unconfigured prices.

## 10. Wanger Hub
No Hub API exists; do not invent endpoints. Define HubClient interface; StandaloneHub backed by own DB; HUB_MODE standalone default; remote mode fails startup until real adapter exists. Wanger Architect owns data; Hub IDs never primary keys. Sharing with Hub/other Wanger services requires privacy disclosure and user authorization. Remote adapter only after approved API spec and contract tests.

## 11. Security baseline
Environment-only config; .env ignored; secret scan. Pydantic validation at boundaries; SQLAlchemy bound parameters. Redis per-user/IP limits with 429 Retry-After. Configured CORS. HSTS, nosniff, Referrer-Policy, Permissions-Policy and CSP compatible with Telegram iframe. Generic errors/request IDs; stack traces server-only. Append-only audit for auth/session, identity link/unlink, tier, blocks, archive/delete, account deletion, admin and AI budget changes. Redact secrets, initData, Authorization and Telegram URLs. File hardening/ownership. Phase 5 automated backups and tested restore.

## 12. Privacy and legal
Accessible privacy policy for bot/Mini App and web. EN/FA Privacy Policy and Terms drafts in Phase 5, marked Draft — needs review. Data minimization and configurable retention. Account deletion covers personal data, projects, files and AI conversations; revoke sessions and identities. Audit records append-only, minimal PII, restricted access and defined retention. Classify data as delete, anonymize or retain for documented legitimate legal/security purpose. Never silently retain identifiable data; never promise total deletion if retention obligation applies. Do not copy copyrighted standards text. Never claim GDPR or other compliance.

## 13. Testing
Pytest unit tests without I/O; integration against real PostgreSQL and Redis, not SQLite; API tests; mocked Telegram bot tests; calculations/auth/authorization/file security/migration tests; empty DB to head. Failure cases matter. Suite runs without paid APIs or real Telegram credentials. Frontend Vitest/Testing Library for forms, auth, translations, RTL and environment adapters. Never weaken/skip/delete failing tests. Auth acceptance: anonymous bot/browser protected access denied; valid Google auth maps correct account; same sub same ID; linking proofs; duplicate prevention; invalid/expired/wrong audience token rejected; ownership; session expiry/logout; deletion. File tests include disguised type, oversize, cross-user access, URL expiry, EXIF, object deletion, retries and recovery.

## 14. CI/CD and Git
GitHub Actions on push/PR: frozen lockfile installs, Ruff lint/format, mypy, backend tests with Postgres/Redis services, frontend typecheck/lint/tests/build from Phase 4, Docker builds, pip/npm audit and secret scan. Pin actions; Dependabot Python/npm/Docker/Actions. If CI unavailable run same local checks and say so. CD Phase 5, deploy main only with manual approval. Frontend/backend may deploy independently, reproducible builds, env-specific API URLs, no secrets in artifacts, verify connectivity. Main is source of truth. Short-lived phase branches, Conventional Commits. Merge completed implementation phases after CI; docs amendment PR stays open for user review. Ask before force push, deleting unmerged branch or rewriting history.

## 15. Documentation
README, ARCHITECTURE, DATABASE, API, SECURITY threat model, DEPLOYMENT including BotFather/webhook/frontend hosting, CALCULATIONS, ROADMAP, DECISIONS, PRODUCT_BRIEF. Update affected docs each phase. Write for a learner with accurate explanations and copy-paste commands.

## 16. Phases and acceptance criteria
### Phase 0 — Inspect and plan, no feature code
Inspect tree, git status, branches/remotes, commits, dependencies, tests, CI/docs; report secrets without printing. Stop if unrelated Wanger bots exist. Save this specification and amendments in PRODUCT_BRIEF; CLAUDE.md under 200 lines with summary, priority, rules, layout, commands, Git rules, current status and plain path to brief. Report repository, architecture/deviations, Phase 1 tasks/later phases, risks/dependencies/inputs and changed files. Original brief allowed Phase 0→1 automatic transition when no blocker; later amendment task explicitly requires stop for user review before implementation, so this amendment PR must not start Phase 1.
### Phase 1 — Foundation
Pinned uv project, env config, FastAPI, async DB/Alembic, JSON logging/request IDs/redaction, errors, security headers/CORS, health/ready, Dockerfiles/Compose, backend CI, dependency/secret scans and docs. Acceptance: compose services, health 200, ready 503 when DB stopped, production fail-fast, empty DB migration, tests for errors/logs/headers/CORS, Ruff/mypy/pytest/Docker CI. Manual local setup by maintainer.
### Phase 2 — Users, Google auth and bot
Migrations users/auth identities/settings/activity/audit; Google OIDC and sessions; central account; secure Telegram linking/initData; bot start/auth gate/preferences/menu/navigation/locales/rate limits; polling/webhook/dedup; HubClient/StandaloneHub; admin roles. Tests: OIDC invalid/expired/wrong issuer/audience/signature; same sub same user; duplicate prevention; anonymous access denied all channels; link proof/conflict; initData; webhook secret/dedup; session/logout; ownership/admin audit. Manual Google auth/link in real Telegram.
### Phase 3 — Calculations
Engine/tools, input normalization, API, bot flows, CALCULATIONS. Test normal/boundary/invalid/hand-checked examples; Persian/Arabic digits; ambiguous rejection; rule warnings; pure imports. Manual rendering/result review.
### Phase 4 — Shared frontend and Mini App
Shared React frontend, browser and Telegram adapters, Google Sign-In, theme, EN/FA RTL, dashboard, calculators, account/settings, CSP/Nginx, frontend CI. Tests type/lint/unit/build/auth/translation/RTL/environment/parity. Manual browser and Telegram mobile/Desktop/Web review.
### Phase 5 — Launch readiness
Production Compose/Nginx/TLS; frontend hosting and backend deployment; main-only CD/manual approval; deployment docs/webhook script; backups/tested restore; monitoring; privacy/terms drafts; privacy route; account deletion; admin broadcast; security review. Fresh server and restore manual checks; first production deploy only after explicit approval.
### Phase 6 — AI
Gateway/provider, AI Architect without project/file features; no-key behavior, bilingual conversations, quotas/request/global budget, usage/errors, disclaimer/deletion tests.
### Phase 7 — Projects
Project API/bot/frontend, recent projects, AI documentation help; cross-user tests, archive/unarchive/audit.
### Phase 8 — Documents
Documents API/bot/frontend, recent files, opt-in image analysis; signature/size/ownership/presigned expiry/EXIF/object deletion/retry/recovery tests.
### Phase 9 — Hardening
Threat model, dependency/container scans, load test, rate tuning, accessibility, backup restore, migration safety, privacy/deletion review, docs pass; fix or document all findings.
Later written spec and explicit approval required: Materials & Standards, Academy, Design Studio, payments/Stars, remote Hub, CAD/BIM. Independent web app is current scope.

## 17. End of every phase
Run relevant tests/Ruff/mypy/frontend/Docker checks; review diff; fix failures or document known issues; update docs and CLAUDE current status; merge completed implementation phase to main; report then stop. Report summary/commands; criteria met/not met; exact checks/results; files; decisions; dependencies/licenses; Persian strings; risks/blockers; user actions. Separate implemented, automatically verified, manually verified, not verified, limitations and blockers.

## 18. Start
Begin with Phase 0; never assume repository is empty. If brief and CLAUDE show later phase, continue from that status and latest user message.

## 19. Official references
Telegram Bot API: https://core.telegram.org/bots/api
Telegram Mini Apps: https://core.telegram.org/bots/webapps
Bots FAQ: https://core.telegram.org/bots/faq
Telegram Stars: https://core.telegram.org/bots/payments-stars
Bot Developer Terms: https://telegram.org/tos/bot-developers
Google OIDC: https://developers.google.com/identity/openid-connect/openid-connect

## Mandatory amendment register
- Product Scope Authority: this file is sole scope authority; older prompts/plans cannot override; scope expansion requires explicit approval.
- Reliable File Deletion: idempotent, retryable, observable, recoverable; retain DB metadata until confirmed object deletion; pending state/outbox; define abandoned/permanent failure and recovery.
- Audit Log and Account Deletion: append-only audit, no user modification/deletion, minimize PII, define fields/events/access/retention, classify delete/anonymize/retain; no silent identifiable retention or false complete-deletion promise.
- Phase Discipline: report implemented/automatically verified/manually verified/not verified/limitations/blockers; no unexecuted test claims; passing tests not production-ready; approval gate applies except explicit Phase 0→1 rule. For this documentation amendment, user explicitly requires stop for review before implementation.
- Independent Web Application: official browser channel, no Telegram dependency; shared frontend/backend/database/domain/authorization/account; separate runtime/auth adapters; responsive desktop/tablet/mobile, RTL/LTR, themes and accessibility.
- Web hosting: evaluate current GitHub Pages terms and SPA/custom-domain/HTTPS/environment/API limits before selection. Static only; no backend, DB, Redis or secrets. Use suitable static host if unsuitable.
- Mandatory Google Sign-In: all users authenticate Google before protected features in every channel. Verified sub is identity key. One central Wanger account; Telegram is linked identity. No anonymous/guest/Telegram-only accounts. Validate OIDC server-side. Telegram initData remains validated but is not sufficient. Link proof required for both identities; no email-only linking or automatic merge. Handle conflicts, email changes, revocation, sessions, deletion and concurrent attempts.
- No forced join: no channel membership, admin contact or manual approval gate.
- No separate product/backend or microservices; Wanger Architect has own runtime, not Telegram Serverless or other bots' shared core.
