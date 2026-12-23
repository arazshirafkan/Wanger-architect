# Phase B — Account and Access Acceptance Report

Date: 2026-12-23  
Repository: `arazshirafkan/wanger-architect`  
Baseline `main`: `23e27b1d52abf64c1468d0b8e9c77f456d12f452`  
Work branch: `phase-b-account-access-acceptance`

## Status

**Source implementation and sandbox-level acceptance are in scope for this report. Live staging/provider acceptance is BLOCKED; Phase B is not complete.**

The account and access implementation already exists on the Phase A-integrated `main` branch. A source review found no justified reason to rewrite working authentication code merely to create activity. The remaining Phase B exit gate is real provider-backed acceptance on an isolated HTTPS staging environment, not another layer of mocks.

## Repository and implementation audit

The current codebase contains the following account/access paths:

- Google OpenID Connect challenge and login endpoints.
- Google ID-token verification through `google-auth`, with configured audience validation, signature/issuer/expiry verification delegated to the library, a required nonce claim and a stable Google `sub` identity key.
- Short-lived, Redis-backed, single-use OIDC nonces and Redis-backed authentication rate limits. Authentication fails closed when Redis is unavailable.
- Central Wanger account creation/login and Google identity mapping by `sub`; verified email is mutable profile data and is not an account merge key.
- Telegram Mini App authentication that requires both a valid Google ID token and server-verified Telegram `initData`.
- Telegram identity linking/unlinking from an authenticated Wanger session, unique identity constraints, conflict handling and concurrency coverage.
- Opaque access sessions and refresh-token families stored as hashes; refresh rotation; reuse revokes the family; one-device and revoke-all session controls.
- Browser refresh through HttpOnly/Secure/SameSite cookies, double-submit CSRF validation and no refresh token in browser JSON responses.
- Telegram Mini App refresh credentials returned to the client for memory-only handling.
- Telegram webhook secret validation, update deduplication and retry-safe release of failed in-progress claims.
- Bot access middleware that requires a linked Wanger account and bilingual sign-in guidance. Telegram channel membership is not required.

Relevant implementation files include `src/wanger_architect/users/routes.py`, `users/google.py`, `users/telegram.py`, `users/service.py`, `bot/handlers.py` and `bot/webhook.py`.

## Sandbox / automated acceptance

The repository already has provider-isolated tests for the critical boundaries:

- `tests/test_google_identity.py`: valid subject/verified-email mapping, missing subject, nonce mismatch, unverified email, verifier rejection, missing client ID and Google verification transport outage.
- `tests/test_telegram_init_data.py`: valid synthetic HMAC, tampering, stale/future timestamps, invalid user IDs and duplicate fields.
- `tests/test_auth_service.py`: Google-sub mapping, email change without account merge, identity-link conflicts, refresh rotation/reuse, logout, account deletion and role allowlist behavior.
- `tests/test_identity_concurrency.py`: concurrent Telegram identity linking cannot assign one Telegram identity to two accounts.
- `tests/test_auth_api.py`: anonymous access denial, browser CSRF enforcement, refresh-cookie attributes, no browser refresh token in JSON and cookie clearing on account deletion.
- `tests/test_telegram_webhook.py`: missing/wrong secret, successful delivery, duplicate suppression, in-progress retry, handler-failure release, malformed payload and body-size checks.
- Frontend Playwright tests cover the mocked browser sign-in gate and protected workspace flows. Pages proxy tests cover the local proxy contract.

These are simulations and automated tests. They do **not** contact Google, Telegram, Cloudflare Pages or a deployed API. The Phase B branch CI and dependency-audit runs are recorded below; earlier Phase A CI results are not substituted for them.

## Corrections made in this Phase B preparation

- The Render Blueprint source branch in `render.yaml` was stale (`phase-2-staging-readiness`) after Phase A consolidated and merged the implementation. This branch retargets the repository manifest to `main`, with auto-deploy remaining disabled. The already-created Render Blueprint resource itself has not yet been retargeted or re-planned.
- The roadmap and repository status are being aligned so code-level identity implementation is not confused with live provider acceptance.
- This report separates automated/synthetic coverage from real staging checks and records the external blockers without inventing successful tests.

## Fresh Phase B automated verification

Tested commit: `a7b7dd2852a97ca77d8729dd80d8ac1f63423708`

- GitHub Actions CI run #51325716858: **success**.
- GitHub Actions dependency audit run #51325716963: **success**.
- Backend Ruff: passed.
- Backend mypy: passed.
- PostgreSQL migration from an empty CI database through `0010_file_deletion`: passed.
- Backend pytest: **172 passed, 3 warnings**.
- Frontend npm dependency audit: passed.
- Frontend TypeScript typecheck: passed.
- Vite production build and security-header verification: passed.
- Cloudflare Pages proxy unit tests: passed.
- Playwright Chromium browser E2E: **11 passed**.
- Docker image build: passed.
- Container migration-head smoke test: passed.

The three Python test warnings are upstream Starlette/httpx TestClient deprecations. GitHub Actions also emitted Node.js 20 deprecation notices for the existing action versions; neither warning caused a failure. The browser E2E suite uses mocked Google/backend boundaries and is not live provider acceptance.

## Live staging acceptance — blocked

The following checks have not been performed and cannot be honestly marked passed:

| Area | Status | Missing prerequisite |
| --- | --- | --- |
| Render API service | Blocked | No confirmed active Render workspace selection; no approved staging service/deployment |
| PostgreSQL | Blocked | No isolated staging database provisioned and connected |
| Redis | Blocked | No isolated staging Redis provisioned and connected |
| Cloudflare Pages runtime | Blocked | No Pages project/origin available through the current connected tools |
| Same-origin proxy and real cookies | Blocked | Requires deployed Pages Function and deployed API |
| Google OAuth | Blocked | Requires dedicated staging Web OAuth client and its public client ID entered in provider settings |
| Telegram Mini App | Blocked | Requires dedicated staging bot, BotFather HTTPS Mini App URL and secret token in provider secret storage |
| Telegram webhook | Blocked | Requires deployed staging API and dedicated staging bot webhook registration |
| Browser refresh/CSRF across browsers | Blocked | Requires deployed HTTPS origin and manual browser verification |
| Backup/restore | Blocked | Requires isolated database plus approved encrypted backup destination |
| Monitoring and alerts | Blocked | Requires deployed service and a verified notification route |

The Render workspace listing returned one workspace, but the Render MCP session reports that no workspace is selected and explicitly requires the user to confirm the workspace before resource mutations. The browser connector is not available in the originating browser context. No Google Cloud, Cloudflare, Neon or Upstash credential/configuration tool is connected in this session. These are access and provider prerequisites, not application-code failures.

No resources were created, no payment method or paid tier was used, no production credential was touched, no production webhook was changed, and AI remains disabled.

## Required evidence to close Phase B

1. Confirm the intended Render workspace in the connected Render account.
2. Provision only the reviewed no-cost staging resources; stop if a card, paid trial, billing authorization or auto-upgrade is requested.
3. Deploy the exact reviewed `main` SHA with auto-deploy disabled and record the deployment ID and Alembic head.
4. Configure the Pages same-origin proxy and verify the actual runtime preserves multiple Set-Cookie headers, CSRF, refresh rotation, logout and no-store behavior.
5. Configure a dedicated staging Google OAuth Web client and verify successful browser sign-in plus rejection of invalid audience/signature/expiry/nonce.
6. Configure a dedicated Telegram test bot and verify Mini App login, cross-channel account identity, link conflicts, webhook authentication, duplicate delivery and retry behavior.
7. Test session inventory, one-device revoke, revoke-all, browser reload and logout in a clean browser profile.
8. Execute an encrypted backup and restore into a separate staging database.
9. Record redacted evidence, request IDs, provider resource IDs, deployment IDs and test timestamps in this report.
10. Remove only temporary resources created for this acceptance run if ongoing staging is not needed.

## Safety boundary

This phase does not authorize production deployment, production OAuth changes, production Telegram webhook changes, paid resources, billing changes, enabling AI, or importing production data. A green CI run and synthetic provider tests are not proof of live sign-in or production readiness.

## Completion decision

**Phase B remains BLOCKED on live staging/provider acceptance.** The source-level implementation is present and the automated sandbox coverage is already in the repository. Do not mark the phase complete until the evidence in the table above is collected from the real isolated staging environment.
