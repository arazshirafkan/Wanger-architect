# Phase 2 — Central Account, Google OIDC and Telegram

Status: implementation in progress. This document distinguishes implemented code from verified behavior. No production provider credentials have been configured and no real Google or Telegram sign-in has been manually tested.

## Implemented in this branch

- Central user model with mutable profile email/display name, language, account status and role.
- Provider identity model with unique (provider, external_id); Google `sub` is the account identity key.
- Opaque random session tokens; only SHA-256 token hashes are persisted. Sessions have expiry and revocation fields.
- Google ID-token verification through Google's maintained `google-auth` verification library, with configured audience validation and issuer/signature/expiry checks delegated to that library.
- Verified Google subject is mandatory. Email is retained only when Google marks it verified; it is never used to find or merge an account.
- Telegram Mini App initData HMAC validation using the bot token, constant-time hash comparison, duplicate-field rejection and an auth-date freshness window.
- Telegram identity link/unlink endpoints require both an authenticated Wanger session and valid Telegram initData. Existing links to another account fail closed.
- Append-only-by-application audit event model for account creation, session creation/revocation and Telegram linking/unlinking.
- Alembic migration for users, auth identities, sessions and audit events.
- Generic application-error response mapping; no protected account endpoint is exposed without a valid Wanger session.
- Production/staging config requires Google client ID, Telegram bot token and a non-default application secret.

## Current API surface

- `POST /api/v1/auth/google` — exchange a Google ID token for a Wanger session.
- `GET /api/v1/auth/me` — current authenticated account.
- `POST /api/v1/auth/logout` — revoke current session.
- `POST /api/v1/auth/telegram/link` — link the Telegram identity proven by initData.
- `POST /api/v1/auth/telegram/unlink` — unlink the Telegram identity proven by initData.

Session tokens are returned once to the client and must be held in memory by browser clients, not localStorage or URLs. A hardened browser cookie/CSRF strategy remains an open implementation decision before frontend integration.

## Not yet implemented

- Real Telegram Bot process, `/start` login handoff, protected command middleware, localized menus, webhook secret validation and update deduplication.
- A secure one-time browser-to-bot account-link handoff for users interacting with the regular Bot rather than Mini App.
- Redis-backed auth rate limiting and abuse controls.
- Admin bootstrap/role management and audited admin operations.
- Session refresh/rotation and explicit concurrent-login/device management policy.
- Google OAuth client setup, authorized origins/redirect configuration and real provider integration test.
- Account deletion workflow and broader account lifecycle.
- Full PostgreSQL integration tests for account creation, uniqueness races, link conflicts, revocation and ownership.
- Manual Google sign-in in browser and Telegram Mini App; real Telegram bot testing.

## Automated acceptance targets

- Valid/invalid/expired/wrong-audience Google tokens.
- Stable subject mapping despite email changes; no email-based merge.
- One Google subject maps to one Wanger account under concurrent attempts.
- Session token is never stored in plaintext; expiry and revocation deny access.
- Anonymous access to all protected account endpoints is denied.
- Telegram initData valid signature, invalid signature, stale/future auth date and malformed/duplicate fields.
- Telegram identity cannot be linked to two Wanger accounts; linking is idempotent for the same account.
- Audit records contain no email, tokens, Telegram profile data or message contents.
- Migration upgrades cleanly from the current main schema.

## Verification record

Not yet run for this branch. CI must be inspected after the pull request is created. Real provider behavior and manual channel checks remain unverified without configured credentials and test accounts.

## Phase gate

This branch is a partial Phase 2 implementation, not a completed phase. Do not merge or deploy until the missing bot handoff, rate limits, integration tests, security review and manual acceptance checks are addressed.