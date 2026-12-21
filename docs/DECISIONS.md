# Architecture Decision Log

These are approved target decisions, not claims of implementation.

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

## Open decisions
- Production host/region, domain, VPS sizing and costs.
- Google OAuth client, authorized domains and redirect URIs.
- GitHub Pages eligibility for production frontend.
- Exact session/cookie implementation after security review.
- Data-retention periods and jurisdiction-specific legal wording.
- Final tiers, quotas, pricing and payment module.
- R2 bucket/provider configuration.
- Whether Wanger Hub will expose a real API and its contract.
