# Phase 3 — AI Architect

Status: implementation is present in the integrated Phase 2 candidate branch and is covered by automated tests. This report separates implemented code from the external-provider and operational gates that remain.

## Implemented

- Provider-independent AI interface with an OpenAI-compatible adapter; credentials remain server-side.
- AI disabled by default. Authenticated requests require explicit per-request consent before text is sent to an external provider.
- Bounded prompt/output sizes, provider timeout, per-user Redis minute rate limit, and fail-closed behavior when Redis is unavailable.
- Durable PostgreSQL usage reservations with a per-user monthly request cap and shared monthly USD budget, serialized using a PostgreSQL transaction-scoped advisory lock.
- Conservative pre-call cost reservation and post-call reconciliation. Unknown provider outcomes remain charged until an active administrator independently verifies provider billing and submits an audited reconciliation.
- Immutable token-price snapshots on reservations; no prompt/completion text in the usage ledger.
- Private saved conversations with separate external-processing and history-storage consent, owner-scoped list/read/continue/delete-one/delete-all, bounded context, message cap, configurable expiry, and account-deletion purge.
- Shared bilingual browser/Telegram Mini App AI interface and Telegram /architect entry point.
- AI safety disclaimer explicitly says generated information is preliminary and is not certified architectural/engineering design, structural-safety assessment, or code-compliance approval.

## Automated verification

The integrated candidate at `b6fe21ed447b7316b8aa494e3cc4100d5b789e5a` passed the recorded CI and dependency audit:
- 146 backend pytest tests, Ruff, mypy, PostgreSQL 16 Alembic upgrade and Docker build.
- Frontend dependency audit, TypeScript, Vite build, security-header checks, 8 Pages Proxy tests and 10 Playwright E2E tests.
- Runtime image migration smoke test and Alembic head enumeration through `0007_ai_conversations`.

These checks are automated evidence only. They do not prove provider billing, live OAuth, Telegram clients, deployed cookies, or public launch readiness.

## Remaining gates (not silently waived)

1. Keep AI disabled until a provider is deliberately selected, its current tokenizer/pricing is independently checked, and exact monthly budget and token prices are configured.
2. Run provider-backed staging acceptance with a dedicated staging credential, never a production credential.
3. Establish and test recurring physical cleanup of expired conversations for inactive users. Expired conversations are hidden immediately; current API/admin cleanup paths do not by themselves guarantee unattended cleanup.
4. Complete privacy/retention review and document the operator workflow for unknown provider outcomes.
5. Native AI replies directly in Telegram bot chat, streaming, image analysis, tool calling, project context, and provider failover are not part of this phase.

## Acceptance decision

The AI Architect code slice is implemented and automated checks are green on the recorded candidate. The phase is **code-complete, not provider-accepted and not production-enabled**. No live provider, paid API, production credential, deployment, or public AI enablement was performed.
