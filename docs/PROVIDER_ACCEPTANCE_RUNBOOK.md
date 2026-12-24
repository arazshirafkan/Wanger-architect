# Phase 2 Provider and Browser Acceptance Runbook

Status: executable acceptance procedure, not evidence that a live provider test has passed. The repository now contains the shared React browser/Telegram Mini App frontend, FastAPI backend, Telegram bot adapter and Cloudflare Pages same-origin API proxy. The remaining gap is provider-side staging provisioning and live acceptance.

## Safety rules

- Use a dedicated staging Google OAuth client, Telegram test bot, staging database and staging Redis.
- Store credentials only in the staging host's secret manager or local untracked `.env`. Never paste bot tokens, OAuth client secrets, ID tokens, initData, access tokens or refresh tokens into chat, issues, PRs or logs.
- Do not use production accounts or the production bot for initial acceptance.
- Do not register or change a production Telegram webhook as part of this runbook.
- Do not enable wildcard CORS.
- Do not mark an acceptance item passed based only on a unit test.

## 1. Staging prerequisites

Provision a staging API with:
- PostgreSQL and Redis reachable only from the application environment.
- HTTPS public API origin.
- A unique `APP_SECRET_KEY` of at least 32 characters.
- `APP_ENV=staging`.
- `GOOGLE_CLIENT_ID` set to the staging Google OAuth web client ID.
- `TELEGRAM_BOT_TOKEN` set to a dedicated test bot token.
- `TELEGRAM_WEBHOOK_SECRET` set to a random value of at least 32 characters.
- `TELEGRAM_MINI_APP_URL` set to the HTTPS staging Mini App URL.
- `CORS_ORIGINS` set to exact frontend origins, comma-separated, with no wildcard.
- Separate staging DB/Redis URLs and no production data.

Run migrations using the same release artifact that will run the API:
```powershell
uv run alembic upgrade head
```
Then verify:
```powershell
uv run alembic current
```
Expected revision: `0010_file_deletion` (current repository migration head).

## 2. Google OAuth configuration

In Google Cloud Console, create a dedicated OAuth 2.0 Web application client for staging.

Configure:
- Authorized JavaScript origins: exact staging browser origin and exact staging Mini App origin if they differ.
- No redirect URI is required for the current Google Identity Services ID-token flow unless the frontend later chooses a redirect-based flow.
- Keep the client ID aligned with backend `GOOGLE_CLIENT_ID`.
- Do not put a client secret in frontend code. The current backend validates the signed ID token against the client ID audience; it does not use a client secret.

The frontend acceptance implementation must:
1. Request `POST /api/v1/auth/google/challenge`.
2. Initialize Google Identity Services with the returned nonce.
3. Receive the Google credential ID token.
4. Send the ID token and exact nonce to `POST /api/v1/auth/google` with `channel=browser`.
5. Keep the access token in memory only; never use localStorage/sessionStorage.
6. Use credentialed fetch for refresh and send the CSRF cookie value in `X-CSRF-Token`.
7. Use the planned Cloudflare Pages same-origin topology: the browser app and `/api/*` proxy share the exact Pages hostname. Keep `VITE_API_BASE_URL` empty in the Pages build. The API upstream origin and proxy secret must remain server-side Function settings; configure the exact Pages origin in backend `CORS_ORIGINS`.

### Browser acceptance

- [ ] A valid Google account creates one Wanger account and receives an access token.
- [ ] The response body does not contain a refresh token.
- [ ] The browser receives `wanger_refresh` as HttpOnly, Secure, SameSite=Lax and scoped to `/api/v1/auth/refresh`.
- [ ] The browser receives `wanger_csrf` as readable, Secure, SameSite=Strict and scoped to `/api/v1/auth`.
- [ ] Refresh with matching CSRF cookie/header rotates both cookies and returns a new access token.
- [ ] Refresh with missing or mismatched CSRF proof returns 403 and does not rotate the token.
- [ ] Logout revokes only the current session family and clears both cookies.
- [ ] A second browser session remains active after the first session logs out.
- [ ] Revoke-one and revoke-all session endpoints behave as documented.
- [ ] The browser app works without Telegram installed or Telegram membership.

## 3. Telegram Mini App acceptance

Create a dedicated test bot with BotFather. Configure the staging Mini App URL and menu button for that bot only.

The Mini App frontend must:
1. Load Telegram's WebApp SDK in the Telegram webview.
2. Read the raw `Telegram.WebApp.initData` string without modifying or reconstructing it.
3. Request a Google nonce from the Wanger API.
4. Obtain a Google ID token using the same staging OAuth client.
5. Send the Google ID token, nonce, `channel=telegram_mini_app` and raw `init_data` to `POST /api/v1/auth/google`.
6. Keep access and refresh tokens out of logs and persistent browser storage. The current API returns the Mini App refresh token in JSON, so the Mini App must keep it in memory or a platform-appropriate secure store and must never expose it to bot messages or URLs.

### Mini App acceptance

- [ ] Login succeeds only when both the Google ID token and Telegram initData are valid.
- [ ] A valid Google ID token without initData is rejected for the Mini App channel.
- [ ] A valid initData payload with an invalid/expired Google token is rejected.
- [ ] Altered, stale, future-dated and duplicate-field initData is rejected.
- [ ] The Telegram identity is linked to the same Wanger account used by browser login.
- [ ] A Telegram identity already linked to another Wanger account is rejected without changing either account.
- [ ] No Telegram channel membership is required.
- [ ] The same Wanger account and project data are visible through browser and Mini App once those product features exist.

## 4. Telegram webhook acceptance

Deploy the staging bot adapter with the staging bot token and webhook secret. Register the staging HTTPS webhook using a secure deployment-side procedure; do not put the bot token or webhook secret in source control, terminal transcripts or tickets.

- [ ] Telegram receives a successful response for a valid update and secret header.
- [ ] Missing/wrong secret is rejected.
- [ ] Re-delivery of a completed update is acknowledged as duplicate and is not dispatched again.
- [ ] A simulated handler failure releases the claim so Telegram can retry.
- [ ] Redis outage returns a retryable service-unavailable response.
- [ ] Logs contain neither the bot token, webhook secret nor message contents.
- [ ] Bot `/start`, `/account` and `/help` work in Persian and English.
- [ ] An unlinked Telegram account is guided to Google Sign-In and cannot access protected bot features.

## 5. Production cookie and security review

Before production approval:
- Confirm every subdomain covered by HSTS `includeSubDomains` is HTTPS-capable.
- Confirm the final frontend/API origins and exact CORS allowlist.
- Test cookies in current Chrome, Firefox and Safari on desktop and mobile.
- Confirm refresh cookies are never sent to unrelated API paths.
- Confirm no bearer token, refresh token, initData or Google credential appears in browser storage, analytics, application logs or error reports.
- Review database roles so the application runtime cannot alter audit trigger definitions or bypass audit policy.
- Define audit retention, backup retention and restore procedures.
- Run a deployment-aware penetration test and remediate all high/critical findings.

## 6. Evidence record

Record each check with:
- Date and staging release commit.
- Environment name (never secret values).
- Browser/device version where applicable.
- Pass/fail/blocked.
- Redacted request ID or CI run ID.
- Defect link and remediation commit for every failure.

Do not attach raw ID tokens, initData, cookies, bot tokens, refresh tokens, database URLs or secret-manager exports to the evidence record.

## Fake-provider acceptance (no external accounts required)

Run the deterministic HTTP-level simulation suite from the repository root:

```powershell
uv run pytest tests/test_auth_provider_simulation.py -q
```

This suite calls the actual FastAPI Google challenge/login endpoints. Google ID-token signature verification, nonce storage, account persistence and refresh-token persistence are replaced with controlled test doubles; Telegram Mini App `initData` is signed with a test-only bot token and validated by the application's real HMAC verifier. The suite verifies browser cookie attributes, no browser refresh token in JSON, Mini App refresh-token response, Telegram identity propagation, invalid/missing Telegram proof and nonce replay rejection. It does not contact Google or Telegram and does not prove real OAuth, Telegram WebView, browser cookie or provider runtime acceptance.

## Current blockers and verified inventory — 24 December 2026

- The Render staging API is deployed at `https://wanger-architect-staging-api.onrender.com`; deployment `dep-dcm4amegekts738bvla0` is reported Live.
- Render application logs show repeated HTTP 200 responses from `/api/v1/ready`. The readiness route probes PostgreSQL and Redis. This does not replace independent external TLS/API verification or browser/provider acceptance.
- Render Free PostgreSQL and Free Key Value are connected to the staging API. The database expires 22 January 2027 and has no managed backups; Key Value persistence is disabled. They must not hold real user data.
- The bilingual static preview is deployed separately at `https://wanger-architect-public-preview.onrender.com/`; it is not the authenticated application.
- The same-origin Cloudflare Pages proxy is implemented and automated-tested, but no Pages project has been provisioned or exercised in the actual Pages runtime.
- Google OAuth settings and Telegram settings remain staging placeholders. No real Google login, Telegram Mini App linking or webhook acceptance has passed.
- No durable S3-compatible object storage, external encrypted backup destination/retention, provider-to-provider restore, configured monitoring alert recipient or verified alert delivery is available.
- The scheduled staging monitor remains skipped until its required environment configuration is supplied.
- Independent external checks of TLS, liveness/readiness and representative API routes, live-host k6, deployed cookie/CSRF/proxy/security checks, and manual desktop/mobile/browser acceptance remain open.
- No production deployment, production credential change, production webhook registration, paid resource, payment method, paid trial or automatic billing change is authorized.

The operator must now complete only the real-provider steps that require account ownership or credentials. Do not replace these steps with mocks and do not record them as passed without redacted evidence.