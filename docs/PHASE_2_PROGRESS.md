# Phase 2 — Central Account, Google OIDC and Telegram

Status: partial implementation in progress. This document distinguishes implemented code from verified behavior. No production provider credentials have been configured and no real Google or Telegram sign-in has been manually tested.

## Implemented in this branch

- Central Wanger user model with mutable profile email/display name, language, account status and role.
- Provider identity model with unique (provider, external_id) and unique (provider, user_id); each account can have at most one identity per provider. Google sub is the account identity key.
- Opaque random session tokens; only SHA-256 token hashes are persisted. Sessions have expiry and revocation fields.
- Google ID-token verification through Google's maintained google-auth library. Audience, issuer, signature and expiry verification are delegated to the library; verified Google sub and a matching one-time OIDC nonce are mandatory. Nonces are short-lived, Redis-backed and single-use.
- Email is retained only when Google marks it verified; it is never used to find or merge an account.
- Telegram Mini App initData HMAC validation using the bot token, constant-time hash comparison, duplicate-field rejection and an auth-date freshness window.
- Telegram Mini App login requires signed initData together with Google ID token; both identities are attached within the account-creation/login transaction.
- Telegram identity link/unlink endpoints require both an authenticated Wanger session and valid Telegram initData. Existing links to another account, or attempts to attach a second Telegram account, fail closed.
- Redis-backed atomic fixed-window rate limits on Google login, Telegram link/unlink and bot messages. Authentication fails closed if Redis is unavailable.
- Telegram Bot adapter with /start, /account and /help; bilingual English/Persian responses; Google sign-in button opens the Mini App; middleware resolves the linked Wanger account and gates unlinked users from protected bot behavior.
- Polling entrypoint for local bot development.
- Webhook endpoint validates Telegram's secret-token header, deduplicates update IDs, and releases failed claims so Telegram can retry rather than silently losing an update.
- Append-only-by-application audit event model for account creation, session creation/revocation and Telegram linking/unlinking.
- Alembic migration for users, auth identities, sessions and audit events.
- Generic application-error response mapping; protected account endpoints require a valid Wanger bearer session.
- Server-side ADMIN_GOOGLE_SUBS allowlist bootstraps admin role from verified Google sub; removing a subject demotes it on next login, and role changes are audited. Clients cannot request roles.
- Production/staging config requires Google client ID, Telegram bot token, webhook secret, HTTPS Mini App URL and a non-default application secret.

## Current API surface

- POST /api/v1/auth/google/challenge — issue a short-lived, single-use OIDC nonce for Google Identity Services.
- POST /api/v1/auth/google — exchange Google ID token plus matching nonce for a Wanger session. Browser login uses channel=browser; Telegram Mini App login must also include raw signed init_data and uses channel=telegram_mini_app.
- GET /api/v1/auth/me — current authenticated account; requires bearer session.
- PATCH /api/v1/auth/preferences — update English/Persian account language and write an audit event.
- POST /api/v1/auth/logout — revoke current session.
- POST /api/v1/auth/telegram/link — link the Telegram identity proven by initData.
- POST /api/v1/auth/telegram/unlink — unlink the Telegram identity proven by initData.
- POST /telegram/webhook — Telegram webhook with secret-token validation and retry-safe update deduplication.

Session tokens are returned once to the client and are intended to be held in memory by browser clients, not localStorage or URLs. A hardened browser cookie/CSRF strategy remains an open implementation decision before frontend integration.

## Not yet implemented

- Read-only `GET /api/v1/admin/audit-events` endpoint restricted to active admin accounts; response intentionally excludes event metadata to avoid turning the audit log into a PII export. Admin write actions and broader operational policy remain unimplemented.
- Session refresh/rotation and explicit concurrent-login/device management policy.
- Google OAuth client setup, authorized origins/redirect configuration and real provider integration test.
- Account deletion workflow and broader account lifecycle.
- Concurrent Telegram identity-link race test is implemented and passed in the latest inspected CI run. Live Telegram webhook delivery and Bot API verification remain untested. Redis nonce single-use, rate-limit thresholds and webhook claim/release/completion behavior are covered by PostgreSQL/Redis CI tests.
- Real BotFather webhook registration, deployed Mini App URL and live Bot API verification.
- Manual Google sign-in in browser and Telegram Mini App; real Telegram bot testing.

## Automated acceptance targets

- Valid/invalid/expired/wrong-audience Google tokens.
- Stable subject mapping despite email changes; no email-based merge.
- One Google subject maps to one Wanger account under concurrent attempts.
- Session token is never stored in plaintext; expiry and revocation deny access.
- Anonymous access to all protected account endpoints is denied.
- Telegram initData valid signature, invalid signature, stale/future auth date and malformed/duplicate fields.
- Telegram identity cannot be linked to two Wanger accounts; linking is idempotent for the same account.
- Rate-limit thresholds and fail-closed Redis behavior.
- Webhook secret rejection, duplicate update suppression and retry after handler failure.
- Audit records contain no email, tokens, Telegram profile data or message contents.
- Migration upgrades cleanly from the current main schema.

## Verification record

Previously inspected CI run on commit 6f4da6e0d3391fa774805f5daea0c56c289739ba completed successfully: Ruff passed; mypy reported no issues in 26 source files; Alembic upgrade head passed against PostgreSQL; pytest reported 25 passed and 1 upstream Starlette/httpx deprecation warning; Docker image build passed. Dependency audit also completed successfully. These historical checks do not verify the newer admin endpoint/test commits. A fresh CI run is required for the current branch head. Real Google/Telegram provider behavior, webhook delivery in a deployed environment and manual channel checks remain unverified because no provider credentials or test accounts are configured.

## Phase gate

This branch is a partial Phase 2 implementation, not a completed phase. Do not merge or deploy until the remaining admin/session lifecycle, integration tests, security review and manual acceptance checks are addressed.
