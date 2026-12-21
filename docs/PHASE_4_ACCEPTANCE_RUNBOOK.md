# Phase 4 — Provider and Client Acceptance Runbook

This runbook requires a staging environment. Do not paste credentials into issues, pull requests or chat.

## Prerequisites

- A staging API reachable over HTTPS.
- A Google OAuth 2.0 Web client ID with the exact staging browser origin registered as an authorized JavaScript origin.
- The same browser origin allowed by backend `CORS_ORIGINS`.
- Google client ID configured in the frontend build as `VITE_GOOGLE_CLIENT_ID`.
- Backend configured with the matching `GOOGLE_CLIENT_ID`, secure application secret, PostgreSQL and Redis.
- For Mini App tests: a dedicated staging bot, BotFather Mini App URL over HTTPS, backend bot token and webhook secret held only in the staging secret manager.
- Browser frontend and API deployed on a same-site topology compatible with the HttpOnly SameSite=Lax refresh cookie.

## Automated browser checks

Run `cd frontend && npm ci && npx playwright install chromium && npm run test:e2e`. The committed `package-lock.json` makes dependency resolution reproducible; use `npm ci` rather than `npm install` for clean installs. The Playwright suite mocks the Google Identity Services boundary and backend responses; it verifies the unauthenticated gate, browser nonce-login request contract, an authenticated rectangle-calculator workflow, Persian RTL shell, the paint-calculator request contract and result rendering, Persian localization of calculator output labels, formula, steps and disclaimer. It does not replace live provider, cookie, CORS or staging acceptance.

## Browser acceptance

1. Open the public browser frontend in a clean browser profile.
2. Confirm protected workspace content is unavailable before Google login.
3. Complete Google login and confirm the backend creates one Wanger account keyed by Google `sub`.
4. Inspect browser storage: no access token or refresh token may appear in localStorage or sessionStorage.
5. Confirm the refresh cookie is HttpOnly, Secure in staging, SameSite=Lax and scoped to `/api/v1/auth/refresh`.
6. Confirm the CSRF cookie is not HttpOnly, Secure in staging, SameSite=Strict and scoped to `/api/v1/auth`; `GET /api/v1/auth/csrf` returns the proof with no-store headers to the allowed frontend origin.
7. Confirm a refresh request without a matching CSRF header fails with 403; a valid refresh rotates the cookie and access token.
8. Reload the page and confirm the session restores without exposing the refresh token to JavaScript.
9. Confirm logout revokes the current device family and clears both cookies.
10. Confirm language preference persists through `PATCH /api/v1/auth/preferences`.

## Telegram Mini App acceptance

1. Open the staging Mini App from the dedicated test bot.
2. Confirm the browser-independent UI adapts to Telegram viewport and safe areas.
3. Sign in with Google inside the Mini App.
4. Confirm the backend receives Google ID token, nonce and raw Telegram initData in the same login request.
5. Confirm Telegram initData alone cannot authenticate a user and Google login without initData is rejected for the Mini App channel.
6. Confirm the Telegram identity links to the same Wanger user and conflicts do not merge accounts.
7. Confirm Mini App API requests use the same Wanger account and data as the browser.
8. Confirm Mini App reload requires a new sign-in because tokens are intentionally memory-only.
9. Confirm sign-out revokes only the current Mini App device family.

## Shared calculator and account checks

- Run every calculator at least once with a hand-checked input and verify units, formulas, warnings and errors.
- Confirm unsupported tools return 404 and invalid inputs return 422.
- Confirm rate limits and fail-closed Redis behavior are observable.
- Confirm one device can be revoked without revoking another device; verify revoke-all separately.
- Test Persian and English, RTL and LTR, narrow mobile widths, keyboard-only navigation, focus visibility and screen-reader labels.

## Evidence to record

Record environment, frontend commit, backend commit, browser/device, test date, pass/fail and redacted request IDs. Never record ID tokens, cookies, refresh tokens, bot tokens or personal data in the evidence report.

## Stop conditions

Stop acceptance on unexpected account linking, token exposure, missing CSRF enforcement, cookie leakage, authorization bypass, incorrect calculation output or cross-account data visibility. File a blocker and do not deploy.
