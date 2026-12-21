# Security and Privacy Design

Status: target controls plus the Phase 2 controls explicitly marked implemented in code. This document is not a security certification.

## Authentication
Google OIDC is mandatory before protected functionality in Telegram Bot, Mini App and browser. Backend validates Google ID token signature, issuer, audience, expiry and a matching one-time OIDC nonce through the Google auth library plus Redis-backed nonce consumption. Verified Google `sub` is the identity key; never email. Telegram Mini App initData is validated server-side using the bot-token HMAC procedure and an auth-date freshness window. It does not replace Google authentication. The current API requires a Google ID token and signed initData together for Mini App login. The regular Bot /start handoff opens the Mini App, where Google ID token and Telegram initData are validated together. The webhook validates the configured X-Telegram-Bot-Api-Secret-Token header and uses short-lived Redis claims plus completion markers so failed update processing can be retried.

Access sessions use opaque random bearer values with a 15-minute default lifetime; refresh tokens have a 30-day default lifetime. Only SHA-256 hashes are stored. Refresh tokens rotate once within a token family; reuse of a consumed token revokes the whole family. Sessions can be revoked. Telegram Mini App receives its refresh token in the API response. Browser refresh tokens use an HttpOnly cookie (Secure in staging/production, SameSite=Lax) and a separate SameSite=Strict CSRF cookie matched against X-CSRF-Token using constant-time comparison. Browser responses do not expose the refresh token. Browser clients must not persist tokens in localStorage/sessionStorage. Authentication routes and bot messages use Redis-backed rate limits and fail closed when Redis is unavailable. Webhook deduplication claims expire if processing fails; successful updates receive a longer-lived completion marker.

## Identity linking
Linking requires an authenticated Wanger session and valid proof of Telegram identity. Unique constraints prevent one Telegram identity from belonging to multiple accounts and prevent multiple Telegram identities on one Wanger account. Conflicts fail closed. No email-based auto-merge. Concurrent attempts must be verified by integration tests.

## Admin roles
Admin role is assigned only from a server-side allowlist of verified Google sub values. The client cannot request a role. Removing an allowlisted subject demotes it on next successful Google login. Role bootstrap and changes are audited. An active-admin-only read endpoint exposes audit event IDs, actor/target internal IDs, event type and timestamp with bounded pagination; it deliberately omits metadata. No admin write or role-management endpoint is exposed. Operator access controls and a complete admin action policy remain unimplemented.

## Authorization
Enforce ownership in services/repositories for every private resource and every channel. Frontend visibility is not authorization. Return 404 for non-owned resources. Test cross-user and cross-channel isolation.

## Secrets/logging
Secrets only in server-side config. Never log passwords, tokens, keys, Google credentials, initData, Authorization headers, token-bearing Telegram URLs, messages or file contents. Structured logs, request IDs, redaction and secret scanning.

## Web/API
Browser refresh uses a double-submit CSRF cookie/header check; credentialed CORS allows only configured origins and explicitly permits X-CSRF-Token. Logout revokes only the current access session's refresh-token family. The authenticated session API supports revoking one family or all families; account deletion remains account-wide. Validate inputs at boundaries; parameterized DB operations; per-user/IP limits; configured CORS; HSTS in staging/production, nosniff, Referrer-Policy and Permissions-Policy. A Content-Security-Policy header is not currently emitted by the FastAPI backend; it must be designed and deployed with the browser/Mini App frontend, including a narrowly scoped Telegram frame policy. Browser refresh CSRF is implemented with double-submit cookie/header validation.

## Audit integrity
Audit events are protected by a PostgreSQL trigger: deletion and content mutation are rejected; actor/target references may only be nulled for account-deletion anonymization. Operator access controls and privileged administrative policy still require review. Minimize payloads: stable internal IDs, event type/time and necessary metadata. Avoid email, usernames, Telegram profile data, messages, file contents and secrets. Define which fields could identify a person.

## Account deletion and retention
Self-service deletion requires an authenticated session and exact confirmation. Current implementation revokes all access sessions and refresh-token families, removes Google/Telegram identity links, clears email/display name, resets role and marks the account deleted. Existing audit actor/target references are anonymized to null while minimal event types/timestamps remain. This covers the current auth/profile schema only. Before projects, AI threads or documents ship, deletion must be extended to those records and to object storage through the durable retryable deletion workflow. Backups and any legally required retention need a documented schedule and restricted access. No compliance claim is made.

## Files
Validate signatures, enforce size/type, strip EXIF, random object keys, short-lived URLs and owner checks. Deletion is idempotent/retryable/recoverable; retain DB tracking until object deletion is confirmed. Detect stale pending deletions, retry transient failures, alert/escalate permanent failures and document operator recovery.

Production deploys, webhook changes, production migrations and paid resources require explicit approval. A green test suite is not a security certification or proof of production readiness.


## Provider and browser acceptance

The executable staging procedure and evidence checklist are in `docs/PHASE_4_ACCEPTANCE_RUNBOOK.md`. The repository includes a shared React browser/Mini App frontend and automated Playwright coverage. Those browser tests mock the Google and backend provider boundary; they do not establish that real Google OAuth, Telegram Mini App delivery, Bot API webhooks, browser cookies on the chosen public domain or deployment work. No staging provider credentials or public endpoint have been provisioned, so live provider acceptance remains outstanding.
