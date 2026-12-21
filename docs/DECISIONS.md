# Architecture Decision Log

These decisions define the approved target architecture. Status labels distinguish accepted product decisions from implementation choices.

## ADR-001 — Modular monolith
Status: Accepted. One codebase and primary database with feature module boundaries. API, bot, worker and frontends call shared services. Avoid duplicated logic and premature distributed-system complexity.

## ADR-002 — Multi-channel product and shared frontend
Status: Accepted. Telegram Bot, Telegram Mini App and independent browser Web Application are access channels to one product. Share frontend where practical, backend, domain services, database, authorization and account-owned data. Environment behavior belongs in adapters; Telegram SDK is optional outside Telegram.

## ADR-003 — Mandatory Google OIDC
Status: Accepted. Google Sign-In is mandatory before protected functionality in every channel. Verified Google sub is stable identity key; email alone is not. Backend validates tokens and creates/retrieves one central account with secure sessions.

## ADR-004 — Telegram identity linking
Status: Accepted. Telegram is a connected channel identity, not a separate account provider. Validate initData in addition to Google authentication. Linking/unlinking requires proof of control of both identities and is audited. No email-based auto-merge.

## ADR-005 — Frontend/backend hosting boundaries
Status: Accepted. GitHub is source control/CI. Static frontend, backend, database, Redis and object storage are separate responsibilities. GitHub Pages is static-only; verify current terms/technical limitations before production selection. No secrets in frontend artifacts.

## ADR-006 — Reliable file deletion
Status: Accepted. Deletion is retryable, idempotent and recoverable. Preserve DB metadata until object deletion is confirmed; use pending-deletion state or transactional outbox. Suggested lifecycle: active → pending_deletion → deleted.

## ADR-007 — Audit integrity and account deletion
Status: Accepted. Audit events are append-only through normal operations, with minimal PII. Define retention/anonymization/deletion together. Classify data to delete, anonymize or retain for documented legitimate legal/security reasons. No silent identifiable retention.

## ADR-008 — Scope authority and phase gates
Status: Accepted. PRODUCT_BRIEF is sole scope authority. Reports distinguish implemented, automated/manual verified, not verified, limitations and blockers. Passing tests alone is not production readiness. Stop at phase gates except explicit transition, subject to latest user instruction.

## ADR-009 — No forced channel membership
Status: Accepted. No forced Telegram channel join, admin contact or manual approval to access product features. Do not add forced-join middleware or gates.

## ADR-010 — Opaque server-side sessions
Status: Implemented provisionally in Phase 2. Generate cryptographically random bearer tokens and persist only SHA-256 token hashes. Sessions have expiry and revocation timestamps. Browser clients must not persist tokens in localStorage or URLs. A secure HttpOnly cookie/CSRF design and refresh rotation remain open decisions before frontend integration.

## ADR-011 — Provider identity uniqueness
Status: Implemented in Phase 2 schema. Enforce unique (provider, external_id) and unique (provider, user_id). This prevents an external identity from being attached to multiple Wanger accounts and limits each account to one identity for each provider. Conflicts fail closed; no automatic merge.

## ADR-012 — Authentication rate limiting
Status: Implemented provisionally in Phase 2. Use atomic Redis fixed-window counters for Google login and Telegram identity link/unlink. Fail closed with 503 if Redis is unavailable. Thresholds are initial defaults and require tuning from observed traffic before production.

## ADR-013 — Admin bootstrap by verified Google subject
Status: Implemented provisionally in Phase 2. Admin role is assigned only when the verified Google sub appears in the server-side ADMIN_GOOGLE_SUBS allowlist. Removing a subject demotes the account on its next successful Google login. Users cannot self-assign roles. Bootstrap and role changes are audited.

## ADR-014 — One-time Google OIDC nonce
Status: Implemented in Phase 2. Backend issues a short-lived nonce through Redis; the Google ID token must contain the same nonce, which is consumed once after successful token verification. Nonce storage failures fail closed.

## Open decisions
- Production host/region, domain, VPS sizing and costs.
- Google OAuth client, authorized domains and redirect URIs.
- GitHub Pages eligibility for production frontend.
- Browser session cookie/CSRF strategy and session refresh/rotation.
- Telegram Bot hosting/topology, webhook secret and one-time browser-to-bot handoff.
- Admin bootstrap and role-management policy.
- Data-retention periods and jurisdiction-specific legal wording.
- Final tiers, quotas, pricing and payment module.
- R2 bucket/provider configuration.
- Whether Wanger Hub will expose a real API and its contract.
