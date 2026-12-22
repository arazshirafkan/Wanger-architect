# Phase 3 — AI Architect

Status: AI application code and operations hardening are implemented on the Phase 3 branch, now proposed as a child of the Phase 4 project-management candidate (PR #22). Automated verification passed on the recorded AI code head; provider-backed staging and scheduler acceptance remain external gates.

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

Final code head: `ae5fa2b20c01d4f969b96f6cec333637b5eea4ec`.

- Backend: 151 pytest tests passed (3 upstream deprecation warnings).
- Ruff: passed.
- mypy: passed across 37 source files.
- PostgreSQL Alembic upgrade: passed.
- Docker image build and runtime migration-file/head smoke test: passed.
- Frontend dependency audit, TypeScript, Vite build and security-header verification: passed.
- Cloudflare Pages API Proxy: 8 tests passed, including forwarding of the scheduled-maintenance authentication header.
- Playwright browser E2E: 10 tests passed.
- GitHub Dependency audit workflow: passed.

CI: https://github.com/arazshirafkan/wanger-architect/actions/runs/50977976335
Dependency audit: https://github.com/arazshirafkan/wanger-architect/actions/runs/50977976449

These checks are automated evidence only. They do not prove provider billing, live OAuth, Telegram clients, deployed cookies, scheduler delivery, or public launch readiness.

## Remaining gates (not silently waived)

1. Keep AI disabled until a provider is deliberately selected, its current tokenizer/pricing is independently checked, and exact monthly budget and token prices are configured.
2. Run provider-backed staging acceptance with a dedicated staging credential, never a production credential.
3. Configure an approved scheduler and a unique `AI_MAINTENANCE_TOKEN` in the backend secret manager; verify a real cleanup run and alert delivery. The endpoint is implemented, but no scheduler or secret has been provisioned.
4. Complete privacy/retention review and perform the documented reconciliation workflow against a real provider billing record.
5. Native AI replies directly in Telegram bot chat, streaming, image analysis, tool calling, project context, and provider failover are not part of this phase.

## Acceptance decision

The AI Architect code slice and the retention/reconciliation operations endpoints are implemented. The final branch CI passed on the recorded code head. The phase remains **not provider-accepted and not production-enabled** until a scheduler is configured and tested, provider pricing is verified, and isolated staging acceptance is complete. No live provider, paid API, production credential, deployment, or public AI enablement was performed.
