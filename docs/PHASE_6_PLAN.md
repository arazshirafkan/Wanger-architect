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

AI must remain disabled unless a deliberate positive monthly budget, both exact provider token prices, credentials and model are configured. Public enablement remains blocked pending validation of the reservation estimate against the selected provider's tokenizer/pricing, a documented operator verification procedure, recurring expiry cleanup, tiered quotas, provider-backed acceptance and final privacy/retention operational review.

## Not implemented

- Native Telegram bot-chat AI flow; shared browser and Telegram Mini App conversation UI is implemented on Draft PR #16.
- Recurring scheduled physical cleanup and provider acceptance are not yet provisioned or tested.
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


## Conversation history and privacy slice on Draft PR #16 (not merged)

- Added PostgreSQL conversation/message tables with cascading message deletion.
- Saved conversations require separate explicit external-processing and history-storage consent. The existing stateless completion route remains stateless.
- Added owner-scoped list/read/continue/delete-one/delete-all endpoints.
- Follow-up provider context is limited to 20 messages and 20,000 characters; each conversation is capped at 100 messages.
- Default expiry is 30 days after the latest turn; configurable from 1 to 365 days. Expired content is hidden immediately and physically purged on owner access or by an active-admin audited cleanup endpoint.
- Account deletion purges saved AI conversations/messages and anonymizes AI usage ledger ownership.
- Added a bilingual AI Architect UI shared by browser and Telegram Mini App, with distinct consent checkboxes and per-turn external-processing consent.
- Added a Telegram `/architect` entrypoint that opens the shared Mini App.

## Remaining before public enablement

- Provision and test a recurring scheduled cleanup job for expired AI conversations; until then, physical cleanup of inactive users' expired rows is not unattended.
- Native Telegram bot-chat AI flow is not implemented; Telegram Mini App and independent browser UI use the shared conversation API.
- Tiered quotas, provider tokenizer/pricing validation, provider-backed acceptance, and full privacy/retention operational review remain outstanding.
- Do not enable AI for public users; AI remains disabled by default.
