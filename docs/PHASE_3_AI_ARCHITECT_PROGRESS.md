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
- A dedicated constant-time authenticated maintenance endpoint for global expired-conversation cleanup, independent of user activity. It deletes message content through database cascades and records an audit count without content.
- A documented daily scheduler contract; the scheduler and secret must be configured in the hosting environment, not committed to Git.
- Unknown-usage reconciliation now requires a non-secret billing evidence reference, stored with the audited reconciliation event.
- AI safety disclaimer explicitly says generated information is preliminary and is not certified architectural/engineering design, structural-safety assessment, or code-compliance approval.

## Automated verification

The Phase A candidate must rerun the complete CI and dependency audit after integration. Earlier recorded runs for the AI operations branch passed, but those results are not a substitute for the final integrated-head run.

The integrated candidate at `b6fe21ed447b7316b8aa494e3cc4100d5b789e5a` passed the recorded CI and dependency audit:
- 146 backend pytest tests, Ruff, mypy, PostgreSQL 16 Alembic upgrade and Docker build.
- Frontend dependency audit, TypeScript, Vite build, security-header checks, 8 Pages Proxy tests and 10 Playwright E2E tests.
- Runtime image migration smoke test and Alembic head enumeration through `0007_ai_conversations`.

These checks are automated evidence only. They do not prove provider billing, live OAuth, Telegram clients, deployed cookies, or public launch readiness.

## Remaining gates

1. Keep AI disabled until a provider is deliberately selected, its current tokenizer/pricing is independently checked, and exact monthly budget and token prices are configured.
2. Run provider-backed staging acceptance with a dedicated staging credential, never a production credential.
3. Configure an approved scheduler and a unique `AI_MAINTENANCE_TOKEN` in the backend secret manager; verify a real cleanup run and alert delivery. The endpoint is implemented, but no scheduler or secret has been provisioned.
4. Complete privacy/retention review and perform the documented reconciliation workflow against a real provider billing record.
5. Native AI replies directly in Telegram bot chat, streaming, image analysis, tool calling, project context, and provider failover are not part of this phase.

## Acceptance decision

The AI Architect code slice and retention/reconciliation operations endpoints are implemented on the Phase A candidate branch. The final integrated-head CI remains pending. The phase is **not provider-accepted and not production-enabled** until a scheduler is configured and tested, provider pricing is verified, and isolated staging acceptance is complete. No live provider, paid API, production credential, deployment, or public AI enablement was performed.
