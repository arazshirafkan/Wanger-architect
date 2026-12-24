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
Secrets only in server-side config. Never log passwords, tokens, keys, Google credentials, initData, Authorization headers, token-bearing Telegram URLs, messages or file contents. Each request receives a validated or generated X-Request-ID returned to the caller; minimal completion logs include method, path, status and duration without query strings or bodies. The logging filter redacts common credentials, cookies and token-bearing query parameters. Logs are currently plain text rather than structured JSON. Repository scanning is now configured in CI: Gitleaks performs full-history secret scanning, Trivy scans the built container image, and CodeQL analyzes supported Python/JavaScript/TypeScript code. These automated checks reduce risk but do not replace secret rotation after exposure, live-host configuration review, dependency remediation or an independent penetration test.

## Web/API
Browser refresh uses a double-submit CSRF cookie/header check; credentialed CORS allows only configured origins and explicitly permits X-CSRF-Token. Logout revokes only the current access session's refresh-token family. The authenticated session API supports revoking one family or all families; account deletion remains account-wide. Validate inputs at boundaries; parameterized DB operations; per-user/IP limits; configured CORS; HSTS in staging/production, nosniff, Referrer-Policy and Permissions-Policy. The FastAPI API does not serve the frontend HTML, so the browser/Mini App CSP belongs on the static frontend host, not on JSON API responses. `frontend/public/_headers` currently defines a Cloudflare Pages-compatible `Content-Security-Policy-Report-Only` policy; it is copied into the production build and checked by CI. It allows only the current app assets, Google Identity Services, the Telegram Web App script and the Google Fonts currently imported by the UI. `frame-ancestors` allows same-origin and `https://web.telegram.org` provisionally; confirm actual Telegram Web embedding origins during live acceptance before enforcement. The policy intentionally does not use `unsafe-inline`, `unsafe-eval` or wildcard sources. The default `connect-src 'self'` assumes the browser API is same-origin or reverse-proxied; if `VITE_API_BASE_URL` points to a separate origin, add that exact HTTPS origin after the deployment topology is approved. This policy is Report-Only and is not an enforced security boundary yet. Browser refresh CSRF is implemented with double-submit cookie/header validation.

## Audit integrity
Audit events are protected by a PostgreSQL trigger: deletion and content mutation are rejected; actor/target references may only be nulled for account-deletion anonymization. Operator access controls and privileged administrative policy still require review. Minimize payloads: stable internal IDs, event type/time and necessary metadata. Avoid email, usernames, Telegram profile data, messages, file contents and secrets. Define which fields could identify a person.

## Account deletion and retention
Self-service deletion requires an authenticated session and exact confirmation. Current implementation revokes all access sessions and refresh-token families, removes Google/Telegram identity links, clears email/display name, resets role and marks the account deleted. Existing audit actor/target references are anonymized to null while minimal event types/timestamps remain. AI usage records contain only internal user ID, period, token counts, cost reservation and status, never prompts or completions. Account deletion sets the usage record user reference to null, retaining aggregate cost-control evidence without the account link. Saved AI conversations and messages are now purged during account deletion. Document objects now use a durable retryable deletion workflow; scheduler provisioning, live provider semantics and alert delivery remain operational acceptance gates. Backups and legally required retention need a documented schedule and restricted access. No compliance claim is made.

## AI provider boundary and cost controls
Every completion request requires an authenticated Wanger session and explicit `consent_to_external_processing=true`. Provider credentials and base URL are server-side only. The stateless completion route does not persist prompts or completions. Saved-conversation routes persist message content only after separate history-storage consent. No project/file context is attached. Requests have bounded prompt length, output tokens, timeout and per-user Redis minute rate limit; Redis failure blocks the request.

Before calling the provider, the API writes a durable usage reservation. PostgreSQL advisory transaction locking serializes all monthly budget reservations and reconciliation across API instances. The reservation is calculated conservatively from prompt length and the full output-token allowance. The per-user monthly request cap and shared monthly spend cap are checked in the same transaction. Provider-reported usage is reconciled afterward. Missing usage or ambiguous provider failures remain charged as `unknown`, so an upstream timeout cannot silently free budget. This estimate is not a formal tokenizer guarantee; verify it against the selected provider before public enablement. An active-admin-only review and reconciliation API is implemented; independent verification against provider billing records remains a manual operator responsibility. AI remains disabled by default and configuration refuses enablement without a positive monthly budget and both token prices.

## Files
Validate signatures and declared MIME type, enforce per-file and per-account quotas, use random object keys and owner checks, and return private/no-store downloads. Deletion uses a durable state machine with retry/backoff and operator recovery. EXIF stripping, malware scanning and signed public URLs are not implemented. The maintenance scheduler, alert route and live provider-specific deletion semantics remain unverified.

Production deploys, webhook changes, production migrations and paid resources require explicit approval. A green test suite is not a security certification or proof of production readiness.


## Provider and browser acceptance

The executable staging procedure and evidence checklist are in `docs/PHASE_4_ACCEPTANCE_RUNBOOK.md`. The repository includes a shared React browser/Mini App frontend and automated Playwright coverage. Those browser tests mock the Google and backend provider boundary; they do not establish that real Google OAuth, Telegram Mini App delivery, Bot API webhooks, browser cookies on the chosen public domain or deployment work. No staging provider credentials or public endpoint have been provisioned, so live provider acceptance remains outstanding.


## AI unknown-usage operator workflow

Only active admins can list and reconcile unknown AI reservations. The list is paginated and omits prompts, completions and provider secrets. Reconciliation requires operator-supplied input/output token counts that have been independently checked against the provider's billing/usage record. The reservation update and `ai.usage_reconciled` audit event are committed in one transaction; only `unknown` rows can transition through this endpoint, preventing replay. The operation uses immutable token price snapshots captured when the reservation was created. The administrator must still verify provider/model/period and token counts before submission. Admin access is inherited from the existing verified-Google-sub allowlist role model. The endpoint cannot query or verify provider billing itself.


Each AI reservation stores immutable per-million input/output price snapshots at creation. Admin reconciliation uses the reservation's captured prices, preventing a later configuration change from rewriting historical usage costs.


## AI conversation privacy and retention (Draft PR #16)

- The stateless completion endpoint continues to store no prompt or answer text.
- Saved conversations require two distinct explicit booleans: consent to send the current prompt to the external provider and consent to save conversation history. A false/missing consent is rejected.
- Each follow-up turn requires fresh external-processing consent. The browser/Mini App UI resets that checkbox after every successful turn.
- Conversation/message reads and writes are scoped to the authenticated owner; non-owned IDs return 404. Concurrent writes to one conversation are serialized with a row lock.
- Provider context is bounded to the latest 20 messages and 20,000 characters. A conversation is capped at 100 stored messages.
- Default retention is 30 days after the latest turn. Expired records are immediately hidden and are physically deleted on owner access or by the active-admin cleanup endpoint. A recurring scheduled cleanup job remains an operational release requirement; do not claim unattended physical deletion until that job is provisioned and tested.
- User-initiated single/all-history deletion hard-deletes conversation rows and their messages. Account deletion does the same and anonymizes the retained AI usage ledger's user reference. Audit records record deletion counts/events only, never prompt/message content.
- The Telegram bot's `/architect` command opens the authenticated shared Mini App. AI text is sent only after the user uses the UI and separately checks external-processing consent. Native bot-chat AI replies are not implemented.


## Durable file deletion and storage quotas (Phase 5)

PDF/JPEG/PNG/WebP uploads are capped at 20 MiB per object and 200 MiB of active files per account. A PostgreSQL transaction-scoped advisory lock serializes quota checks for the same account. File type is detected from signatures and must match the declared content type; filenames are reduced to a safe leaf name. Downloads require active ownership and are marked private/no-store with nosniff.

Deletion is asynchronous and durable. The user request only records pending_deletion; object bytes are removed by the authenticated maintenance endpoint. Retryable failures use bounded exponential backoff; ten failed attempts move the record to deletion_failed for operator review. The row is retained until deletion succeeds. On success, the row becomes a minimal tombstone and original filename, checksum, storage key, owner and project associations are scrubbed. Account deletion anonymizes and queues all remaining files rather than attempting an unbounded synchronous object-storage loop. The maintenance endpoint requires a unique FILE_MAINTENANCE_SECRET of at least 32 characters outside development/test.

Limitations: image EXIF stripping and malware scanning are not implemented; S3-compatible deletion checks bucket versioning and fails closed for enabled/suspended versioning; provider-specific behavior and retention must still be checked before production. A scheduler and alert route are not provisioned, and the cleanup endpoint has not been exercised against a live S3-compatible service. Do not claim unattended deletion or production acceptance until those operations are tested.
