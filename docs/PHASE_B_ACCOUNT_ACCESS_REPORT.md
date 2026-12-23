# Phase B — Account and Access Acceptance Report

Date: 2026-12-23  
Repository: `arazshirafkan/wanger-architect`  
Main commit: `f737fce05e9fca0e2c6e67a3a1004584bf0d5222`

## Status

**Code-level implementation and simulated provider acceptance: COMPLETE. Live staging/provider acceptance: BLOCKED.**

The Google OIDC, central Wanger identity, Telegram linking, browser cookies/CSRF, device sessions and webhook security implementation is present. The additional fake-provider suite exercises the actual FastAPI routes and central account services without contacting Google or Telegram.

This closes the requested fake-environment acceptance work. It does not prove live Google OAuth, a real Telegram bot/Mini App, Cloudflare Pages runtime, deployed HTTPS cookies, backup/restore or production readiness.

## Implementation audit

The current codebase includes:

- Google OpenID Connect challenge and login endpoints.
- Google ID-token verification with configured audience validation, signature/issuer/expiry checks delegated to `google-auth`, required nonce validation and stable Google `sub` identity.
- Short-lived, Redis-backed, single-use OIDC nonces and authentication rate limits. Authentication fails closed when Redis is unavailable.
- Central Wanger account creation/login. Google `sub` is the identity key; verified email is mutable profile data and is not an account-merge key.
- Telegram Mini App authentication requiring both a valid Google ID token and server-verified Telegram `initData`.
- Telegram identity linking/unlinking, unique identity constraints, conflict handling and concurrency coverage.
- Hashed opaque access sessions and refresh-token families, refresh rotation, reuse detection/revocation, one-device revoke and revoke-all.
- Browser refresh via HttpOnly/Secure/SameSite cookies, double-submit CSRF and no refresh token in browser JSON.
- Telegram Mini App refresh credentials returned for memory-only handling.
- Telegram webhook secret validation, update deduplication and retry-safe release of failed claims.
- Bot access middleware requiring a linked Wanger account, with bilingual sign-in guidance.

Relevant source includes `src/wanger_architect/users/routes.py`, `users/google.py`, `users/telegram.py`, `users/service.py`, `bot/handlers.py` and `bot/webhook.py`.

## Simulated provider acceptance

Added `tests/test_auth_provider_simulation.py` with five tests:

1. Browser Google login through the real FastAPI challenge/login routes, with a controlled synthetic Google verifier and in-memory one-time nonce/persistence doubles. It checks Secure/HttpOnly/SameSite cookies, no browser refresh token in JSON and nonce replay rejection.
2. Browser login followed by Telegram Mini App login using the same synthetic Google subject, verifying both routes resolve to the same simulated Wanger account.
3. Telegram Mini App login rejects tampered `initData` and does not create/link an account.
4. Telegram Mini App login rejects missing `initData`.
5. An ephemeral PostgreSQL integration test uses the real `login_with_google` and refresh-token service paths. It verifies that the Google identity and Telegram identity persist against one Wanger user, with two session families and refresh tokens. Only Google token verification and OIDC nonce storage are simulated; the test database transaction is rolled back.

Telegram `initData` in the harness is signed with a test-only bot token and validated by the application's actual HMAC and timestamp verification implementation.

The harness does not call Google or Telegram endpoints, use real provider accounts, or modify staging/production data. It does not validate Google's real signing keys/client configuration, a production Telegram bot identity, Telegram WebView behavior, Cloudflare Pages, or real browser cookies on a deployed HTTPS origin.

## Exact-head automated verification

Tested PR head: `c4c9145e197ee5f7b01e7180a1b8594b294837b2`  
Merged by PR #31 as: `f737fce05e9fca0e2c6e67a3a1004584bf0d5222`

- GitHub Actions CI run #51332602487: **success**.
- GitHub Actions dependency audit run #51332602547: **success**.
- Backend pytest: **177 passed, 3 warnings**.
- Ruff and mypy: passed.
- PostgreSQL migration from an empty CI database through `0010_file_deletion`: passed.
- Frontend dependency audit, TypeScript typecheck, Vite production build and security-header verification: passed.
- Cloudflare Pages proxy unit tests: passed.
- Playwright Chromium browser E2E: **11 passed**.
- Docker image build and container migration-head smoke test: passed.

Run links: [CI](https://github.com/arazshirafkan/wanger-architect/actions/runs/51332602487) · [Dependency audit](https://github.com/arazshirafkan/wanger-architect/actions/runs/51332602547) · [PR #31](https://github.com/arazshirafkan/wanger-architect/pull/31).

The three Python warnings are upstream Starlette/httpx TestClient deprecations. GitHub Actions also emitted Node.js 20 deprecation notices for existing action versions; no warning caused a test failure.

## Render staging resources

Two free resources were created in `Araz Shirafkan's Workspace` (`tea-csp5nlt6l47c73b3135g`):

| Resource | ID | Region | State and limitation |
| --- | --- | --- | --- |
| PostgreSQL Free | `dpg-dclrku2fngtc73dk8l7g-a` | Frankfurt | Available; PostgreSQL 18; temporary instance expires 2027-01-22 |
| Key Value Free | `red-dclrl3g473hc73anu3cg` | Frankfurt | Available; Valkey 8.1.13; persistence disabled, volatile |

[PostgreSQL dashboard](https://dashboard.render.com/d/dpg-dclrku2fngtc73dk8l7g-a) · [Key Value dashboard](https://dashboard.render.com/r/red-dclrl3g473hc73anu3cg).

Neither resource is connected to an API service and no migrations have run against them. The existing unrelated `Wanger-sec` service was inspected only and left untouched.

The Render Blueprint source now targets `main`, keeps auto-deploy disabled, and declares the mandatory file-maintenance and S3-compatible storage environment variables. The Blueprint resource itself has not been re-planned or deployed.

## Live staging acceptance — blocked

| Area | Status | Remaining prerequisite |
| --- | --- | --- |
| Render API service | Not deployed | Staging secrets and provider configuration are not available |
| PostgreSQL / Valkey | Provisioned, not connected | Temporary/volatile free resources need explicit operational acceptance |
| Cloudflare Pages | Not configured | Pages project, HTTPS origin and server-side proxy bindings |
| Google OAuth | Not configured | Dedicated staging Web OAuth client and client ID |
| Telegram Mini App | Not configured | Dedicated test bot, BotFather HTTPS Mini App URL and secret token |
| Telegram webhook | Not configured | Deployed staging API and dedicated test-bot webhook registration |
| Real browser cookies/CSRF | Not tested | Deployed HTTPS Pages origin and API |
| S3-compatible storage | Not configured | Staging bucket, endpoint and credentials |
| Backup/restore | Not tested | Isolated database and approved encrypted backup destination |
| Monitoring/alerts | Not tested | Deployed service and verified alert delivery |

The connected tools in this session do not expose Cloudflare Pages or Google Cloud configuration. No staging Google OAuth client, Telegram test bot, or S3-compatible storage credentials have been supplied. A web service was deliberately not deployed with placeholder credentials: the application fails closed when required staging configuration is absent.

## Required evidence to close live staging acceptance

1. Decide whether the temporary PostgreSQL and volatile Key Value free resources are acceptable; replace them if durable staging is required.
2. Enter unique staging-only `APP_SECRET_KEY`, `PAGES_PROXY_SECRET`, `FILE_MAINTENANCE_SECRET`, `TELEGRAM_WEBHOOK_SECRET`, Google client ID, Telegram test-bot token, HTTPS Mini App URL, Pages origin and S3-compatible storage credentials in provider secret managers. Never put secrets in GitHub or chat.
3. Provision Cloudflare Pages and its server-side `API_ORIGIN` / `API_PROXY_SECRET` bindings.
4. Deploy the reviewed `main` SHA with auto-deploy disabled; record deployment ID and Alembic head.
5. Verify the Pages proxy preserves multiple Set-Cookie headers, CSRF, refresh rotation, logout and no-store behavior.
6. Verify real Google sign-in and rejection of invalid audience, signature, expiry and nonce.
7. Verify Telegram Mini App login, cross-channel identity, link conflicts, webhook authentication, duplicate delivery and retry behavior using a dedicated test bot.
8. Test session inventory, one-device revoke, revoke-all, browser reload and logout in a clean browser profile.
9. Execute an encrypted backup and restore into a separate staging database.
10. Record redacted evidence, provider resource IDs, deployment IDs and test timestamps.

## Safety boundary

No paid plan, paid trial, payment method, production credential, production webhook or production data was touched. AI remains disabled. No production deployment is authorized by this phase.

**Decision:** The requested fake-environment authentication acceptance is complete and merged. Live staging/provider acceptance remains blocked and must not be represented as completed.
