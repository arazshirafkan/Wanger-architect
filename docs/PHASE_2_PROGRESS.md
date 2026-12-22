# Phase 2 — Central Account, Google OIDC and Telegram

Status: Phase 2 implementation snapshot. Later frontend, AI, project and document capabilities are tracked in their dedicated phase reports. This document distinguishes implemented code from verified behavior. No production provider credentials have been configured and no real Google or Telegram sign-in has been manually tested.

## Implemented in this branch

- Central Wanger user model with mutable profile email/display name, language, account status and role.
- Provider identity model with unique (provider, external_id) and unique (provider, user_id); each account can have at most one identity per provider. Google sub is the account identity key.
- Opaque random access tokens; only SHA-256 hashes are persisted. Access sessions default to 15 minutes. Refresh tokens default to 30 days, are SHA-256 hashed, single-use, rotated within a token family, and replay revokes the family. Explicit session revocation is implemented.
- Google ID-token verification through Google's maintained google-auth library. Audience, issuer, signature and expiry verification are delegated to the library; verified Google sub and a matching one-time OIDC nonce are mandatory. Nonces are short-lived, Redis-backed and single-use.
- Email is retained only when Google marks it verified; it is never used to find or merge an account.
- Telegram Mini App initData HMAC validation using the bot token, constant-time hash comparison, duplicate-field rejection and an auth-date freshness window.
- Telegram Mini App login requires signed initData together with Google ID token; both identities are attached within the account-creation/login transaction.
- Telegram identity link/unlink endpoints require both an authenticated Wanger session and valid Telegram initData. Existing links to another account, or attempts to attach a second Telegram account, fail closed.
- Redis-backed atomic fixed-window rate limits on Google login, Telegram link/unlink and bot messages. Authentication fails closed if Redis is unavailable.
- Telegram Bot adapter with /start, /account and /help; bilingual English/Persian responses; Google sign-in button opens the Mini App; middleware resolves the linked Wanger account and gates unlinked users from protected bot behavior.
- Polling entrypoint for local bot development.
- Webhook endpoint validates Telegram's secret-token header, deduplicates update IDs, and releases failed claims so Telegram can retry rather than silently losing an update.
- Audit event model plus PostgreSQL immutability trigger: DELETE and content changes are rejected; actor/target references can only be nulled during account-deletion anonymization.
- Alembic migration for users, auth identities, sessions and audit events.
- Generic application-error response mapping; protected account endpoints require a valid Wanger bearer session.
- Server-side ADMIN_GOOGLE_SUBS allowlist bootstraps admin role from verified Google sub; removing a subject demotes it on next login, and role changes are audited. Clients cannot request roles.
- Production/staging config requires Google client ID, Telegram bot token, webhook secret, HTTPS Mini App URL and a non-default application secret.

## Current API surface

- POST /api/v1/auth/google/challenge — issue a short-lived, single-use OIDC nonce for Google Identity Services.
- POST /api/v1/auth/google — exchange Google ID token plus matching nonce for a Wanger session. Browser login uses channel=browser; Telegram Mini App login must also include raw signed init_data and uses channel=telegram_mini_app.
- GET /api/v1/auth/me — current authenticated account; requires bearer session.
- PATCH /api/v1/auth/preferences — update English/Persian account language and write an audit event.
- POST /api/v1/auth/refresh — rotate a single-use refresh token; reuse revokes the token family.
- GET /api/v1/auth/sessions — list device/session families for the current account.
- DELETE /api/v1/auth/sessions — revoke every device family owned by the current account.
- DELETE /api/v1/auth/sessions/{family_id} — revoke one device family owned by the current account.
- POST /api/v1/auth/logout — revoke only the current device family.
- POST /api/v1/auth/delete-account — exact-confirmation self-service deletion for current auth/profile data.
- POST /api/v1/auth/telegram/link — link the Telegram identity proven by initData.
- POST /api/v1/auth/telegram/unlink — unlink the Telegram identity proven by initData.
- POST /telegram/webhook — Telegram webhook with secret-token validation and retry-safe update deduplication.

Telegram Mini App receives refresh tokens in the JSON response. Browser refresh tokens use an HttpOnly cookie (Secure in staging/production, SameSite=Lax) plus a separate SameSite=Strict CSRF cookie matched against X-CSRF-Token. Browser responses do not expose refresh tokens. Access sessions and refresh-token families share an opaque family ID. Logout revokes only the current family; account deletion revokes all families.

## Additional review artifacts

- `docs/PHASE_2_SECURITY_REVIEW.md` records source-level security findings and the required acceptance gates.
- `docs/PROVIDER_ACCEPTANCE_RUNBOOK.md` defines staging setup, browser/Google/Telegram acceptance steps and evidence requirements. It is not a penetration test or security certification.
- `docs/ADMIN_POLICY.md` defines a proposed least-privilege permission model. Admin write endpoints remain disabled until the product owner approves the permission groups and operating rules.
- `docs/DELETION_POLICY.md` defines the durable deletion contract now used by project, AI-conversation and document workflows. Their code exists in later Draft phases; external cleanup and full staging acceptance remain separate gates.

## Not yet implemented

- Admin write actions and broader operational policy remain unimplemented; only the active-admin read-only audit listing endpoint exists.
- Device session inventory and per-device revocation are implemented. Each login creates a refresh-token family bound to its access sessions; refresh rotation preserves that family. Logout revokes only the current device family. Existing access sessions are invalidated during migration because they cannot be reliably mapped to a device. Session inventory is limited to the 50 most recently created families. Device labels and user-agent-based recognition are not implemented.
- Staging Google OAuth client setup and provider-backed acceptance remain outstanding; mocked verifier tests do not replace a real Google ID-token flow.
- Automated tests cover Google verifier success/failure/transport outage, Telegram initData validity/tampering/freshness/duplicate fields, webhook secret/success/duplicate/retry behavior, refresh rotation/reuse, transaction rollback and independent device-session revocation. Live Telegram webhook delivery and Bot API verification remain untested.
- Real BotFather webhook registration, deployed Mini App URL and live Bot API verification.
- Manual Google sign-in in browser and Telegram Mini App; real Telegram bot testing. The shared React browser and Mini App frontend was added in the later Phase 4 work and is tracked in `docs/PHASE_4_PROGRESS.md`.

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
- Audit records contain no email, tokens, Telegram profile data or message contents; PostgreSQL trigger rejects event-content mutation and deletion.
- Migration upgrades cleanly from the current main schema.

## Verification record

Latest CI run 50817306666 on final code commit ebb1f08f2a9767771220f30e94142bd852db81bd completed successfully: Ruff passed; mypy passed; Alembic upgrade head passed against PostgreSQL 16 including migration 0005; pytest reported 49 passed and 1 upstream Starlette/httpx TestClient deprecation warning; Docker build passed. Dependency audit run 50817306694 also passed. These are automated checks only. Real Google/Telegram provider behavior, webhook delivery in a deployed environment and manual channel checks remain unverified because no provider credentials or test accounts are configured.

## Phase gate

This branch is a partial Phase 2 implementation, not a completed phase. Do not merge or deploy until the current test expansion passes CI, the browser/Mini App frontend exists, provider-backed staging acceptance is recorded, and the production operator/database access review and penetration test are complete. Admin write endpoints remain separately gated on explicit policy approval.
