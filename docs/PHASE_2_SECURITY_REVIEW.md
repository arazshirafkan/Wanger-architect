# Phase 2 Security Review

Review type: source-level static review of the authentication, Telegram adapter, admin audit-read endpoint, migrations and current security documentation. This is not a penetration test, provider verification, deployment review or security certification.

Review baseline: Phase 2 implementation through Draft PR #5, reviewed on 2026-12-21.

## Findings and status

### Resolved in Draft PR #5 — per-device session lifecycle

Access sessions are bound to refresh-token families. Initial login creates one family for its access and refresh credentials; refresh rotation preserves that family. Authenticated users can list their recent session families and revoke one family. Logout revokes only the current family; account deletion remains account-wide.

Migration 0005 revokes legacy access sessions because their original device-family association cannot be reconstructed safely. Session inventory is bounded to the 50 most recently created families.

Residual limitation: the current model identifies a session family, not a physical device. Human-readable device labels, user-agent parsing, trusted-device recognition and per-device reauthentication are not implemented.

### Resolved in Draft PR #4 — login issuance atomicity

Google account/identity creation, access-session creation, refresh-family creation and related audit writes now share one database transaction. A rollback regression test covers failure before commit.

### Resolved in Draft PR #4 — access-session activity metadata

Authenticated activity updates last_used_at no more than once every five minutes, reducing writes while retaining a useful activity timestamp.

### Medium — browser cookie security depends on deployment topology

The refresh cookie is scoped to /api/v1/auth/refresh and SameSite=Lax; the CSRF cookie is scoped to /api/v1/auth and SameSite=Strict. Secure is enabled in staging/production. Correct operation depends on browser app and API being deployed under a compatible same-site arrangement and on exact credentialed CORS origins.

Required remediation: document the canonical production origin topology and test real browser cookie behavior on that topology.

### Medium — provider and webhook behavior remains unverified

Google ID-token verification and Telegram initData/webhook validation have unit coverage, but no real Google OAuth client, Telegram bot, public HTTPS endpoint, BotFather webhook registration or deployed Mini App has been exercised.

Required remediation: run provider-backed acceptance tests using credentials stored only in deployment secret storage.

### Low — audit event policy is not yet a complete operational control

Database immutability is implemented for event content and deletion, with actor/target anonymization permitted. This does not by itself control who can read production audit records, protect database-owner credentials, or define retention and export procedures.

Required remediation: restrict database/operator access, monitor privileged reads, define retention and test production database role separation.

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
- Account deletion revokes all current credentials and removes current external identity links.
- CI run 50817306666 on commit ebb1f08f2a9767771220f30e94142bd852db81bd passed Ruff, mypy, Alembic upgrade including migration 0005, 49 pytest tests and Docker build; dependency audit run 50817306694 passed.

## Remaining acceptance gate

Do not mark Phase 2 security review complete until:
1. The browser and Telegram Mini App frontend are implemented and production-like cookie topology is tested in real browsers.
2. Google and Telegram provider-backed tests pass.
3. Production operator/database access and audit retention are reviewed.
4. A separate deployment-aware penetration test is performed.

No live production system was accessed during this source review.

## Additional automated coverage added after the recorded CI run

Draft PR #5 now includes tests for Google verifier transport outages, unverified email handling, Telegram future/duplicate initData, successful webhook dispatch, duplicate webhook suppression, retry-claim release, invalid update IDs, and browser refresh-cookie rotation attributes. These tests are covered by CI run 50817306666 on commit ebb1f08f2a9767771220f30e94142bd852db81bd, which passed all 49 tests.


### Additional hardening in the current review

- Concurrent browser and Mini App refresh attempts now share one in-flight rotation promise in the frontend. A Playwright regression test issues two protected requests with an expired access token and asserts that only one single-use refresh token is consumed.
- Telegram webhook claims now distinguish `done` from `processing`; active claims produce a retryable 503 instead of an acknowledged duplicate. A five-minute lease allows recovery after worker termination, and a regression test covers the in-progress response.
- These changes are covered by the PR CI runs after completion; they do not replace provider-backed staging tests.
