# Phase 6 — AI Gateway and AI Architect

## Implemented on Draft PR #15 (not merged)

- Provider contract and OpenAI-compatible HTTP adapter; server-side credentials only.
- Authenticated completion endpoint with explicit per-request external-processing consent.
- AI disabled by default, bounded prompt/output/timeouts and Redis per-user minute rate limit.
- PostgreSQL usage reservation ledger with no prompt/completion content stored.
- Per-user monthly request quota and shared monthly spend ceiling.
- Atomic reservation/reconciliation using a PostgreSQL transaction-scoped advisory lock shared across API instances.
- Reserve worst-case estimated cost before provider request; reconcile with provider-reported usage afterward.
- Provider failures and missing usage leave a reservation in `unknown` state and continue consuming budget. This is deliberately fail-closed because upstream processing may have occurred.
- CI uses mocked provider transport and PostgreSQL integration tests; no paid API or external credentials are required.

## Budget safety model and limits

The reservation estimates up to four input tokens per Unicode character plus the configured maximum output tokens. This is a conservative estimate, not a tokenizer guarantee. After the response, provider-reported token usage replaces the estimate only when both token counts are valid. If usage is missing, or a request fails after it may have reached the provider, the reservation remains charged as unknown. Unknown reservations remain charged until an active administrator independently verifies provider usage and uses the audited reconciliation endpoint. The endpoint is implemented, but provider-side verification remains a manual operator responsibility.

The shared monthly budget is serialized with a PostgreSQL advisory transaction lock. Do not replace this with a Redis counter or an unlocked read/modify/write. The per-user monthly quota counts all reservations, including unknown outcomes. No prompts, completions or project data are written to the usage ledger.

AI must remain disabled unless a deliberate positive monthly budget, both exact provider token prices, credentials and model are configured. Public enablement remains blocked pending review of the reservation estimate against the selected provider's tokenizer/pricing, a documented operator verification procedure, deletion/retention policy, provider-backed acceptance and user-facing AI flows.

## Not implemented

- Conversations/history/context management and privacy controls.
- Frontend AI Architect UI and Telegram conversation flow.
- Project/file context, image analysis, tool calling, streaming or provider failover.
- Independent provider billing verification and an operator runbook/checklist remain manual; the admin review/reconciliation API is implemented.
- Live provider acceptance. The repository work uses no paid service or external provider credential.

## Acceptance

- Authentication and consent tests.
- Reservation, quota and monthly budget tests against PostgreSQL.
- Provider tests use mocked HTTP transport.
- Ruff, mypy, Alembic/PostgreSQL migration, pytest, Docker build and dependency audit must pass.


## Operator reconciliation workflow

An active administrator can inspect unknown provider outcomes through `GET /api/v1/ai/admin/usage/unknown` (bounded pagination, maximum 100 rows). The list intentionally contains only reservation ID, internal user ID, billing period, reserved amount and creation time; it exposes no prompt, completion or provider credential.

After independently checking the provider's billing/usage record, the administrator can submit the confirmed input/output token counts to `POST /api/v1/ai/admin/usage/{reservation_id}/reconcile`. The endpoint accepts only an existing `unknown` reservation, calculates cost using the configured token prices, marks it completed and writes an `ai.usage_reconciled` audit event in the same database transaction. Repeated reconciliation and reconciliation of a non-unknown record are rejected. The operator is responsible for selecting the correct provider billing period/model and verifying that configured prices match the provider's actual price schedule. The endpoint does not contact the provider or infer missing usage.


The reservation stores immutable input/output token prices captured at request time. Later configuration changes therefore do not alter the cost calculation when an unknown request is reconciled.
