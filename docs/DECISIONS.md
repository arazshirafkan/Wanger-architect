# Architecture Decision Log

This log records approved direction and provisional implementation constraints. It does not claim that any application feature has been implemented.

## ADR-001 — Modular monolith

**Status:** Accepted  
**Decision:** Build Wanger Architect as a modular monolith with one codebase and one primary application database. API, Telegram Bot, browser Web App, and Telegram Mini App are interfaces/adapters over shared application services.  
**Reason:** Avoid duplicated business logic and premature distributed-system complexity.  
**Consequences:** Modules must have clear boundaries; domain logic must not depend on Telegram, HTTP, persistence, or UI frameworks.

## ADR-002 — Multi-channel product with shared application core

**Status:** Accepted  
**Decision:** Support Telegram Bot, Telegram Mini App, and an independent browser Web App as access channels to the same product. Share backend services, domain rules, authorization, and account-owned data. Reuse the frontend codebase where practical.  
**Reason:** Users must have a consistent product experience and shared data regardless of entry point.  
**Consequences:** Environment-specific behavior belongs in adapters; channel-specific UI must not fork business rules.

## ADR-003 — Mandatory Google authentication

**Status:** Accepted  
**Decision:** Google Sign-In using OpenID Connect is mandatory before any protected Wanger Architect functionality is available, regardless of access channel. Public informational pages may remain unauthenticated.  
**Identity rule:** Use the verified Google OIDC `sub` as the stable external identity key. Email address alone is not a sufficient identity key.  
**Consequences:** Validate tokens server-side; create/retrieve one internal Wanger Architect account; maintain secure application sessions; never trust frontend identity claims.

## ADR-004 — Telegram is a linked access identity, not a parallel account

**Status:** Accepted  
**Decision:** Telegram authentication data does not independently create or authenticate a Wanger Architect account. Telegram `initData` must still be validated, and the Telegram identity must be linked to the already Google-authenticated central account through a secure proof-of-control flow.  
**Consequences:** Prevent duplicate identity associations and account takeover; audit link/unlink operations; do not merge accounts automatically based on matching email addresses.

## ADR-005 — Frontend hosting is separate from backend hosting

**Status:** Accepted  
**Decision:** GitHub hosts source code and CI/CD workflows. A static hosting provider may host the compiled frontend. FastAPI, PostgreSQL, Redis, and object storage require appropriate application/data hosting.  
**GitHub Pages:** Treat as static-only. Do not rely on it for backend execution, database access, secrets, or privileged API operations. Its suitability for the production application must be checked against current GitHub terms and technical limitations before selection.  
**Consequences:** Frontend and backend deployment/configuration are independently managed.

## ADR-006 — Reliable object deletion

**Status:** Accepted  
**Decision:** File deletion must be retryable, idempotent, and recoverable. Do not permanently remove the database record before successful object deletion. Use a documented pending-deletion lifecycle or transactional outbox.  
**Suggested lifecycle:** `active → pending_deletion → deleted`.  
**Consequences:** Failed object-storage deletion remains observable and retryable; cleanup and retention behavior must be documented.

## ADR-007 — Audit integrity and privacy-aware account deletion

**Status:** Accepted  
**Decision:** Audit events are append-only through normal application operations, but audit records must not retain unnecessary personal data or deleted content. Define retention, anonymization, and deletion rules together.  
**Consequences:** Keep only the minimum event metadata needed for legitimate security/accountability purposes; never log secrets or sensitive document contents.

## ADR-008 — Scope authority and phase gates

**Status:** Accepted  
**Decision:** The amended Engineering Brief is the single source of truth. Older prompts and informal ideas do not expand scope. Each phase has explicit automated and manual acceptance criteria, and unexecuted tests must never be reported as passing.  
**Consequences:** Stop at phase gates for review, except for any explicit transition authorized by the approved brief. A successful build alone does not establish production readiness.

## Open decisions

The following must not be silently invented:

- Final production hosting providers and regions.
- Google OAuth client configuration and authorized domains.
- Whether a separate Wanger-wide identity service will exist and its API contract; until it exists, the product must use its own local account identity without fake remote integration.
- Final subscription tiers, quotas, pricing, and payment implementation.
- Production data-retention periods and jurisdiction-specific legal requirements.
- Final GitHub Pages eligibility for the production SaaS frontend.
- Exact deployment and backup providers.
