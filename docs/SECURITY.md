# Security and Privacy Design

Status: target controls, not implemented controls.

## Authentication
Google OIDC is mandatory before protected features in Telegram Bot, Mini App and browser. Backend validates signature, issuer, audience, expiry and required claims. Use verified Google sub, never email alone, as identity key. Never trust frontend claims. Telegram initData is validated server-side using official HMAC rules but cannot replace Google auth. Sessions need secure server-side handling, expiry, revocation and logout. Linking requires proof of both identities; conflicts fail closed; no email-based auto-merge. Rate-limit auth and address enumeration, CSRF, fixation and brute force.

## Authorization
Enforce ownership in services/repositories for every private resource and every channel. Frontend visibility is not authorization. Return 404 for non-owned resources. Test cross-user and cross-channel isolation.

## Secrets/logging
Secrets only in server-side config. Never log passwords, tokens, keys, Google credentials, initData, Authorization headers, token-bearing Telegram URLs, messages or file contents. Structured logs, request IDs, redaction and secret scanning.

## Web/API
Validate inputs at boundaries; parameterized DB operations; per-user/IP limits; configured CORS; HSTS, nosniff, Referrer-Policy, Permissions-Policy and CSP. CSP must support verified Telegram iframe origins without opening arbitrary framing. Add CSRF controls appropriate to session design.

## Audit integrity
Audit is append-only through normal application operations; users cannot edit/delete history. Restrict reads to authorized operators. Audit auth/session, Google/Telegram link/unlink, account lifecycle, tier changes, blocks, archive/delete, admin and AI budget changes. Minimize payloads: stable internal IDs, event type/time and necessary metadata. Avoid email, usernames, Telegram profile data, messages, file contents and secrets. Define which fields could identify a person.

## Account deletion and retention
Inventory personal data across users, identities, projects, files, AI threads, activity, sessions, caches and backups. Classify each category as delete, irreversibly anonymize, or retain for a documented legitimate legal/security purpose with restricted access and retention period. Revoke sessions and identity links; queue object deletion while retaining minimum tracking metadata to complete/recover it. Never silently retain identifiable data. Do not promise complete deletion if documented legal retention applies. Jurisdiction-specific periods and legal wording require review; no compliance claim is made.

## Files
Validate signatures, enforce size/type, strip EXIF, random object keys, short-lived URLs and owner checks. Deletion is idempotent/retryable/recoverable; retain DB tracking until object deletion is confirmed. Detect stale pending deletions, retry transient failures, alert/escalate permanent failures and document operator recovery.

Production deploys, webhook changes, production migrations and paid resources require explicit approval. A green test suite is not a security certification or proof of production readiness.
