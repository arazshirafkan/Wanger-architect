# Phase B — Account and Access Acceptance Report

Date: 2026-12-23  
Repository: `arazshirafkan/wanger-architect`  
Baseline `main`: `23e27b1d52abf64c1468d0b8e9c77f456d12f452`  
Work branch: `phase-b-account-access-acceptance`

## Status

**Source implementation and sandbox-level acceptance are complete. Minimal free Render database/cache resources have now been provisioned, but the API service and provider-backed acceptance remain BLOCKED; Phase B is not complete.**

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
| Render API service | Blocked | Free staging database/cache exist; API service is not deployed because mandatory staging secrets and external provider configuration are missing |
| PostgreSQL | Provisioned, not connected | Render Free PostgreSQL `dpg-dclrku2fngtc73dk8l7g-a`, Frankfurt, PostgreSQL 18; temporary Free instance expires 2027-01-22; no API connection or migration run yet |
| Redis / Valkey | Provisioned, not connected | Render Free Key Value `red-dclrl3g473hc73anu3cg`, Frankfurt, Valkey 8.1.13; in-memory with persistence off; no API connection yet |
| Cloudflare Pages runtime | Blocked | No Pages project/origin available through the current connected tools |
| Same-origin proxy and real cookies | Blocked | Requires deployed Pages Function and deployed API |
| Google OAuth | Blocked | Requires dedicated staging Web OAuth client and its public client ID entered in provider settings |
| Telegram Mini App | Blocked | Requires dedicated staging bot, BotFather HTTPS Mini App URL and secret token in provider secret storage |
| Telegram webhook | Blocked | Requires deployed staging API and dedicated staging bot webhook registration |
| Browser refresh/CSRF across browsers | Blocked | Requires deployed HTTPS origin and manual browser verification |
| Backup/restore | Blocked | Requires isolated database plus approved encrypted backup destination |
| Monitoring and alerts | Blocked | Requires deployed service and a verified notification route |

The Render account exposes one workspace, `Araz Shirafkan's Workspace` (`tea-csp5nlt6l47c73b3135g`). During this continuation, two free Frankfurt staging resources were created there: PostgreSQL `dpg-dclrku2fngtc73dk8l7g-a` and Key Value `red-dclrl3g473hc73anu3cg`. Both reported `available` on the subsequent read. The PostgreSQL Free resource is temporary and reports expiry on 2027-01-22; Free Key Value is volatile and has persistence disabled. Neither resource is connected to an API service and no migrations have run. The existing `Wanger-sec` service was inspected and left untouched. The connected tools do not expose Cloudflare Pages or Google Cloud configuration, and no dedicated Google OAuth client, Telegram test bot, or S3-compatible storage credentials have been supplied. These are provider prerequisites, not application-code failures.

Only the two free staging data resources above were created. No paid plan, paid trial, payment method, production credential, production webhook, or production data was touched. AI remains disabled.

## Required evidence to close Phase B

1. Keep the existing free resources only if their temporary/volatile limitations are acceptable; otherwise replace them with approved durable no-cost providers before relying on them.
2. Configure all mandatory staging-only secrets in provider secret managers, including unique `APP_SECRET_KEY`, `PAGES_PROXY_SECRET`, `FILE_MAINTENANCE_SECRET`, `TELEGRAM_WEBHOOK_SECRET`, a staging Google client ID, a dedicated Telegram test-bot token, HTTPS Mini App URL, exact Pages origin, and S3-compatible storage endpoint/bucket/credentials. Never paste secrets into chat or GitHub.
3. Provision the Cloudflare Pages project and server-side `API_ORIGIN` / `API_PROXY_SECRET` bindings.
4. Deploy the exact reviewed `main` SHA with auto-deploy disabled and record the deployment ID and Alembic head.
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


## Staging provisioning update — 2026-12-23

- Render workspace: `Araz Shirafkan's Workspace` (`tea-csp5nlt6l47c73b3135g`).
- PostgreSQL Free: `wanger-architect-staging-db`, ID `dpg-dclrku2fngtc73dk8l7g-a`, Frankfurt, PostgreSQL 18, status `available`; expires 2027-01-22. Dashboard: https://dashboard.render.com/d/dpg-dclrku2fngtc73dk8l7g-a
- Key Value Free: `wanger-architect-staging-kv`, ID `red-dclrl3g473hc73anu3cg`, Frankfurt, Valkey 8.1.13, status `available`, persistence `off`. Dashboard: https://dashboard.render.com/r/red-dclrl3g473hc73anu3cg
- No web service was created: the application deliberately fails closed in staging unless Google, Telegram, proxy, app and file-maintenance secrets plus HTTPS origins and S3-compatible storage are configured. Placeholder credentials would produce a misleading and insecure deployment.
- Existing unrelated `Wanger-sec` service was inspected only; no settings or deployment were changed.
- The API service, Cloudflare Pages proxy, live Google/Telegram acceptance, browser cookie tests, backup/restore and alert delivery remain blocked. Therefore Phase B remains open.
