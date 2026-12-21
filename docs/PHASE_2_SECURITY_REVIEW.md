# Phase 2 Security Review

Review type: source-level static review of the Phase 2 pull-request diff and current implementation. This is not a penetration test, provider verification, deployment review, or security certification.

Review baseline: PR #3 head inspected on 2026-12-21. The review is limited to the authentication, Telegram adapter, admin audit-read endpoint, migrations, and current security documentation.

## Findings

### High — device-level session lifecycle is incomplete

The current access-session model stores one row per issued access token. Refresh-token families are not bound to a stable device-session record. Logout revokes every access session and refresh family for the account. There is no user-facing active-session inventory or per-device revoke operation.

Impact: users cannot identify and selectively terminate a compromised device. A logout from one device unexpectedly terminates all devices, while operational visibility is insufficient.

Required remediation before Phase 2 acceptance:
- Introduce a stable device-session entity.
- Bind every access session and refresh-token family to it.
- Add authenticated list-current-sessions and revoke-one-session operations.
- Keep a separate revoke-all-sessions operation.
- Update last-used timestamps safely and avoid retaining raw IP addresses or full user-agent strings.
- Ensure account deletion revokes all device sessions.

### Medium — refresh-token issuance is a separate transaction from login

Google login commits the user/access session before the route issues the refresh token in a second transaction. A failure during refresh-token issuance can leave a valid access session without a refresh credential.

Required remediation: make account/session/access/refresh issuance atomic, or implement explicit compensating revocation if issuance fails. Add a failure-injection test.

### Medium — current access-session activity metadata is not maintained

The session model has last_used_at, but the inspected authentication path does not update it. Session inventory and compromise review would therefore show stale activity.

Required remediation: update last_used_at with throttling or a bounded write strategy, and test that the timestamp advances without creating a write on every request.

### Medium — browser cookie security depends on deployment topology

The refresh cookie is scoped to /api/v1/auth/refresh and SameSite=Lax; the CSRF cookie is scoped to /api/v1/auth and SameSite=Strict. Secure is enabled in staging/production. Correct operation depends on browser app and API being deployed under a compatible same-site arrangement and on exact credentialed CORS origins.

Required remediation: document the canonical production origin topology, test real browser cookie behavior on that topology, and reject wildcard origins in production (already enforced by settings validation).

### Medium — provider and webhook behavior remains unverified

Google ID-token verification and Telegram initData/webhook validation have unit coverage, but no real Google OAuth client, Telegram bot, public HTTPS endpoint, BotFather webhook registration, or deployed Mini App has been exercised.

Required remediation: run provider-backed acceptance tests using credentials stored only in deployment secret storage.

### Low — audit event policy is not yet a complete operational control

Database immutability is implemented for event content and deletion, with actor/target anonymization permitted. This does not by itself control who can read production audit records, protect database-owner credentials, or define retention and export procedures.

Required remediation: restrict database/operator access, monitor privileged reads, define retention, and test the production database role separation.

## Positive controls observed

- Google identity uses verified stable sub, not email.
- Google token verification delegates signature, issuer, audience and expiry checks to Google's maintained library.
- OIDC nonce is Redis-backed and single-use.
- Telegram initData is checked server-side with HMAC and freshness validation.
- Telegram identity linking has uniqueness constraints and conflict handling.
- Opaque access and refresh credentials are persisted as SHA-256 hashes.
- Refresh tokens are single-use and replay revokes their family.
- Browser refresh uses HttpOnly cookie plus double-submit CSRF proof.
- Admin bootstrap is based on a server-side Google-sub allowlist.
- Audit event content is protected by a PostgreSQL trigger.
- Account deletion revokes current credentials and removes current external identity links.
- Automated checks recorded in docs/PHASE_2_PROGRESS.md passed for the inspected code revision.

## Acceptance gate

Do not mark Phase 2 security review complete until:
1. Device-session lifecycle findings are fixed and covered by tests.
2. Login/refresh issuance atomicity is fixed and covered by failure-injection tests.
3. Production cookie topology is tested in a real browser.
4. Google and Telegram provider-backed tests pass.
5. Production operator/database access and audit retention are reviewed.
6. A separate deployment-aware penetration test is performed.

No live production system was accessed during this source review.
